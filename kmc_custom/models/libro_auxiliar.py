# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import logging


from datetime import datetime, timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date

_logger = logging.getLogger(__name__)


TC_POR_CUENTA = {
    '1212002': 3.7504,
    '37030105': 3.7260,
    '37030106': 3.7260,
    '37030104': 3.7260,
    '37030107': 3.7260,
    '45010101': 3.7420,
    '45010102': 3.7420,
    '45010103': 3.7420,
    '45020107': 3.7420,
    '45050208': 3.7420,
    '45050102': 3.7420,
    '45050104': 3.7420,
    '45050207': 3.7420,
}


class LibroAuxiliar(models.Model):
    _name = 'libro.auxiliar'
    _description = 'LIBRO AUXILIAR'

    @api.depends('date_from', 'date_to')
    def _compute_name(self):
        for record in self:
            if record.date_from and record.date_to:
                record.name = 'Libro Auxiliar {0} => {1}'.format(
                    format_date(self.env, fields.Date.to_string(record.date_from)),
                    format_date(self.env, fields.Date.to_string(record.date_to)),
                )

    name = fields.Char(
        string='Nombre',
        default='/',
        compute='_compute_name',
        store=True,
    )
    date_from = fields.Date(string='Fecha Desde')
    date_to = fields.Date(string='Fecha Hasta')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.company.currency_id,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        default=lambda self: self.env.user.company_id,
    )
    line_ids = fields.One2many(
        comodel_name='libro.auxiliar.line',
        inverse_name='libro_auxiliar_id',
        string='Detalle del libro',
        readonly=True,
    )
    tipo_cuenta = fields.Selection(selection=[
        ('T', 'Todas las cuentas'),
        ('S', 'Seleccionar cuentas contables'),
    ], string='Cuentas contables', default='T')
    account_ids = fields.Many2many(
        comodel_name='account.account',
        string='Seleccionar cuentas',
        domain="[('company_id', '=', company_id),('deprecated', '=', False)]",
    )

    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente/Proveedor'
    )

    partner_vat = fields.Char(
        string='RUC/DNI'
    )

    def generar(self):
        _logger.info('=== INICIO DE GENERACIÓN DE LIBRO AUXILIAR ===')

        # -RG- Cuentas que solo deben mostrar importes en SOLES (USD = 0) ---
        TC_ONLY_PEN_CODES = {'67060100', '6760000', '7760000'}

        # -RG- Prefijos de asientos que también deben considerarse solo SOLES ---
        PEN_ONLY_MOVE_PREFIXES = ('CAMBI/', 'AJUST/')

        def is_pen_only_move(ml):
            """Devuelve True si la línea pertenece a un asiento CAMBI/ o AJUST/."""
            txt = f"{ml.move_id.name or ''} {ml.move_id.ref or ''}".upper()
            return any(pfx in txt for pfx in PEN_ONLY_MOVE_PREFIXES)

        # Filtro principal del periodo
        domain = [
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted'),
            ('company_id', '=', self.company_id.id),
        ]
        if self.tipo_cuenta == 'S':
            domain.append(('account_id', 'in', self.account_ids.ids))
        if self.partner_id:
            domain.append(('partner_id', '=', self.partner_id.id))
        if self.partner_vat:
            domain.append(('partner_id.vat', '=', self.partner_vat))

        move_line_ids = self.env['account.move.line'].search(domain)
        _logger.info('Total líneas encontradas en el periodo: %s', len(move_line_ids))

        self.line_ids.unlink()
        lineas = []
        sequence = 1

        usd_currency = self.env['res.currency'].search([('name', '=', 'USD'), ('active', '=', True)], limit=1)
        currency_pen = self.env['res.currency'].search([('name', '=', 'PEN'), ('active', '=', True)], limit=1)

        def obtener_tipo_cambio(fecha):
            if not usd_currency:
                return 1.0
            rate = self.env['res.currency.rate'].search([
                ('currency_id', '=', usd_currency.id),
                ('name', '<=', fecha)
            ], order='name desc', limit=1)
            return rate.rate_pe if rate else 1.0

        # -RG- Apertura fija 01/08/2024 ---
        AUG_START = fields.Date.from_string('2024-08-01')
        saldos_fijos_1ago2024 = {
            '1212000': (4098600.80, 0.0), '150101': (22504.18, 0.0), '150103': (0.0, 0.0),
            '37030102': (8645.10, 0.0), '37030108': (0.0, 0.0), '4011100': (0.0, 0.0), '4011300': (19104.76, 0.0),
            '4212000': (0.0, 3746161.78), '4212002': (0.0, 136855.45), '4212005': (0.0, 0.0),
            '4241001': (0.0, 11524.00), '45010101': (0.0, 147676.72), '45050101': (0.0, 788.89),
            '6091098': (0.0, 0.0), '6091099': (0.0, 0.0), '6091200': (0.0, 0.0),
            '63070104': (0.0, 0.0), '6911100': (14128632.93, 0.0), '7910000': (0.0, 0.0),
            '940001': (0.0, 0.0), '950001': (0.0, 0.0), '970001': (0.0, 0.0),
            '1041024': (0.0, 0.0), '37030106': (3126.18, 0.0), '6443000': (0.0, 0.0), '65090501': (49811.36, 0.0),
        }

        # Recorremos por cuenta con movimientos en el periodo
        for account_id in move_line_ids.mapped('account_id'):
            _logger.info('===== CUENTA: %s - %s =====', account_id.code, account_id.name)
            es_tc_solo_pen_cuenta = (account_id.code in TC_ONLY_PEN_CODES)

            # -------- SALDO INICIAL (CORREGIDO) --------
            ultimo_dia_mes_anterior = self.date_from - timedelta(days=1)

            debe_ini = haber_ini = 0.0
            total_usd_ini = 0.0

            tiene_apertura_fija = (account_id.code in saldos_fijos_1ago2024)
            open_debe = open_haber = 0.0

            # 1) Si el periodo inicia exactamente el 01/08/2024 y hay apertura fija: usar saldos fijos
            if self.date_from == AUG_START and tiene_apertura_fija:
                open_debe, open_haber = saldos_fijos_1ago2024[account_id.code]
                debe_ini, haber_ini = open_debe, open_haber

                if not es_tc_solo_pen_cuenta:
                    # Referencia de USD para el inicial: tc del día anterior a la apertura
                    rate_ini = obtener_tipo_cambio(ultimo_dia_mes_anterior)
                    divisor_ini = rate_ini if self.currency_id == currency_pen else 1.0
                    total_usd_ini = (debe_ini / divisor_ini) - (haber_ini / divisor_ini)

            else:
                # 2) Si el periodo inicia DESPUÉS de 01/08/2024 y hay apertura fija:
                #    S.I. = apertura fija + movimientos desde 01/08/2024 hasta el último día anterior.
                if self.date_from > AUG_START and tiene_apertura_fija:
                    open_debe, open_haber = saldos_fijos_1ago2024[account_id.code]

                    # USD de la apertura (mismo criterio que el caso 1)
                    if not es_tc_solo_pen_cuenta:
                        rate_open = obtener_tipo_cambio(AUG_START - timedelta(days=1))
                        divisor_open = rate_open if self.currency_id == currency_pen else 1.0
                        total_usd_ini += (open_debe / divisor_open) - (open_haber / divisor_open)

                    # Domain para movimientos desde la apertura hasta el último día anterior
                    domain_ini = [
                        ('date', '>=', AUG_START),
                        ('date', '<=', ultimo_dia_mes_anterior),
                        ('move_id.state', '=', 'posted'),
                        ('account_id', '=', account_id.id),
                        ('company_id', '=', self.company_id.id),
                    ]
                    if self.partner_id:
                        domain_ini.append(('partner_id', '=', self.partner_id.id))
                    if self.partner_vat:
                        domain_ini.append(('partner_id.vat', '=', self.partner_vat))

                    ml_ini = self.env['account.move.line'].search(domain_ini)

                    mov_debe = mov_haber = 0.0
                    for ml in ml_ini:
                        mov_debe += ml.debit
                        mov_haber += ml.credit

                        # USD por línea (respeta PEN-only por cuenta y CAMBI/AJUST)
                        if not (es_tc_solo_pen_cuenta or is_pen_only_move(ml)):
                            rate_line = obtener_tipo_cambio(ml.date)
                            divisor = rate_line if self.currency_id == currency_pen else 1.0

                            tc_ap = TC_POR_CUENTA.get(account_id.code) if 'TC_POR_CUENTA' in globals() else None
                            if tc_ap and ml.name and 'apertura' in ml.name.lower():
                                divisor = tc_ap

                            if divisor:
                                total_usd_ini += (ml.debit / divisor) - (ml.credit / divisor)

                    debe_ini = open_debe + mov_debe
                    haber_ini = open_haber + mov_haber

                else:
                    # 3) Caso normal (sin apertura fija): acumular todo hasta el último día anterior
                    es_enero_primero = (self.date_from.day == 1 and self.date_from.month == 1)
                    es_cuenta_6_9 = (account_id.code and account_id.code[:1] in ['6', '7', '8', '9'])

                    if not (es_enero_primero and es_cuenta_6_9):
                        domain_ini = [
                            ('date', '<=', ultimo_dia_mes_anterior),
                            ('move_id.state', '=', 'posted'),
                            ('account_id', '=', account_id.id),
                            ('company_id', '=', self.company_id.id),
                        ]
                        if self.partner_id:
                            domain_ini.append(('partner_id', '=', self.partner_id.id))
                        if self.partner_vat:
                            domain_ini.append(('partner_id.vat', '=', self.partner_vat))

                        ml_ini = self.env['account.move.line'].search(domain_ini)
                        for ml in ml_ini:
                            debe_ini += ml.debit
                            haber_ini += ml.credit

                            if not (es_tc_solo_pen_cuenta or is_pen_only_move(ml)):
                                rate_line = obtener_tipo_cambio(ml.date)
                                divisor = rate_line if self.currency_id == currency_pen else 1.0

                                tc_ap = TC_POR_CUENTA.get(account_id.code) if 'TC_POR_CUENTA' in globals() else None
                                if tc_ap and ml.name and 'apertura' in ml.name.lower():
                                    divisor = tc_ap

                                if divisor:
                                    total_usd_ini += (ml.debit / divisor) - (ml.credit / divisor)

            total_ini = debe_ini - haber_ini
            rate_final = obtener_tipo_cambio(self.date_to) or 1.0

            # -------- LÍNEA SALDO INICIAL --------
            lineas.append((0, 0, {
                'move_line_id': False,
                'fecha': False,
                'name': 'Saldo Inicial',
                'account_id': account_id.id,
                'currency_id': self.currency_id.id,
                'debe': debe_ini,
                'haber': haber_ini,
                'total': total_ini,
                'debe_usd': 0.0 if es_tc_solo_pen_cuenta else ((debe_ini / rate_final) if self.currency_id.name == 'USD' else (debe_ini if self.currency_id == currency_pen else debe_ini)),
                'haber_usd': 0.0 if es_tc_solo_pen_cuenta else ((haber_ini / rate_final) if self.currency_id.name == 'USD' else (haber_ini if self.currency_id == currency_pen else haber_ini)),
                'total_usd': 0.0 if es_tc_solo_pen_cuenta else total_usd_ini,
                'rate_pe': rate_final,
                'sequence': sequence,
            }))
            sequence += 1

            # Acumulados del periodo
            total = total_ini
            total_usd = 0.0 if es_tc_solo_pen_cuenta else total_usd_ini
            debe_periodo = haber_periodo = 0.0

            # -------- MOVIMIENTOS DEL PERIODO --------
            for move_line_id in move_line_ids.filtered(lambda x: x.account_id == account_id).sorted('date'):
                rate_line = obtener_tipo_cambio(move_line_id.date)
                divisor = rate_line if self.currency_id == currency_pen else 1.0

                tc_apertura = TC_POR_CUENTA.get(account_id.code) if 'TC_POR_CUENTA' in globals() else None
                if tc_apertura and move_line_id.name and 'apertura' in move_line_id.name.lower():
                    divisor = tc_apertura

                # Política USD por línea (cuenta-only o CAMBI/AJUST)
                es_pen_only_line = es_tc_solo_pen_cuenta or is_pen_only_move(move_line_id)

                if es_pen_only_line:
                    debe_usd = 0.0
                    haber_usd = 0.0
                else:
                    debe_usd = move_line_id.debit / divisor if divisor else 0.0
                    haber_usd = move_line_id.credit / divisor if divisor else 0.0
                    total_usd += debe_usd - haber_usd

                debe_periodo += move_line_id.debit
                haber_periodo += move_line_id.credit
                total += move_line_id.debit - move_line_id.credit

                _logger.info('[%s] %s | D: %.2f H: %.2f | TC: %.4f | Solo-PEN: %s | Total USD: %.2f',
                            move_line_id.date, move_line_id.name,
                            move_line_id.debit, move_line_id.credit,
                            divisor, 'SI' if es_pen_only_line else 'NO', total_usd)

                lineas.append((0, 0, {
                    'move_line_id': move_line_id.id,
                    'fecha': move_line_id.date,
                    'name': move_line_id.name,
                    'account_id': account_id.id,
                    'currency_id': self.currency_id.id,
                    'debe': move_line_id.debit,
                    'haber': move_line_id.credit,
                    'total': total,
                    'debe_usd': debe_usd,
                    'haber_usd': haber_usd,
                    'total_usd': 0.0 if es_pen_only_line else total_usd,
                    'rate_pe': rate_line,
                    'sequence': sequence,
                }))
                sequence += 1

            # -------- SALDO FINAL --------
            lineas.append((0, 0, {
                'move_line_id': False,
                'fecha': False,
                'name': 'Saldo Final',
                'account_id': account_id.id,
                'currency_id': self.currency_id.id,
                'debe': debe_periodo,
                'haber': haber_periodo,
                'total': total,
                'debe_usd': 0.0 if es_tc_solo_pen_cuenta else ((debe_periodo / rate_final) if self.currency_id.name == 'USD' else debe_periodo),
                'haber_usd': 0.0 if es_tc_solo_pen_cuenta else ((haber_periodo / rate_final) if self.currency_id.name == 'USD' else haber_periodo),
                'total_usd': 0.0 if es_tc_solo_pen_cuenta else total_usd,
                'rate_pe': rate_final,
                'sequence': sequence,
            }))
            sequence += 1

        self.write({'line_ids': lineas})
        _logger.info('=== FIN DE LIBRO AUXILIAR ===')

    def descargar_excel(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 16,
            'bold': True,
            'align': 'center',
        })
        subtitulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 10,
            'bold': True,
        })
        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
        })
        data_style = wb.add_format({
            'num_format': '#,##0.00',
        })

        fch_actual = fields.Datetime.context_timestamp(self, fields.Datetime.now())
        fch_actual_str = fch_actual.strftime("%Y-%m-%d %H:%M:%S")
        ws.merge_range('A1:N1', '{0}'.format(self.company_id.name), subtitulo_style)
        ws.merge_range('A2:N2', 'LIBRO AUXILIAR', titulo_style)
        ws.merge_range('A3:N3', 'DEL {0} AL {1}'.format(
            format_date(self.env, fields.Date.to_string(self.date_from)),
            format_date(self.env, fields.Date.to_string(self.date_to)),
        ), titulo_style)
        ws.merge_range('A4:N4', 'Procesado en: {0}'.format(
            fch_actual_str
        ), subtitulo_style)
        ws.write(6, 0, 'CUENTA', subtitulo_style)
        ws.write(6, 1, 'COMPROBANTE', subtitulo_style)
        ws.write(6, 2, 'FECHA', subtitulo_style)
        ws.write(6, 3, 'RUC', subtitulo_style)
        ws.write(6, 4, 'NOMBRE', subtitulo_style)
        ws.write(6, 5, 'DESCRIPCION', subtitulo_style)
        ws.write(6, 6, 'CC SCC', subtitulo_style)
        ws.write(6, 7, 'DEBITOS PEN', subtitulo_style)
        ws.write(6, 8, 'CREDITOS PEN', subtitulo_style)
        ws.write(6, 9, 'SALDO MOV PEN.', subtitulo_style)
        ws.write(6, 10, 'DEBITOS USD', subtitulo_style)
        ws.write(6, 11, 'CREDITOS USD', subtitulo_style)
        ws.write(6, 12, 'SALDO MOV USD.', subtitulo_style)
        ws.write(6, 13, 'TC.', subtitulo_style)

        for num, line in enumerate(self.line_ids):
            ws.write(7 + num, 0, line.account_id.display_name if line.account_id.display_name else '')
            ws.write(7 + num, 1, line.comprobante if line.comprobante else '')
            ws.write(7 + num, 2, line.fecha if line.fecha else '', fch_style)
            ws.write(7 + num, 3, line.move_line_id.partner_id.vat if line.move_line_id.partner_id.vat else '')
            ws.write(7 + num, 4, line.move_line_id.partner_id.name if line.move_line_id.partner_id.name else '')
            ws.write(7 + num, 5, line.name if line.name else '')
            ws.write(7 + num, 6, line.move_line_id.move_id.centro_costo_id.name if line.move_line_id.move_id.centro_costo_id.name else '')
            ws.write(7 + num, 7, line.debe if line.debe else 0.00, data_style)
            ws.write(7 + num, 8, line.haber if line.haber else 0.00, data_style)
            saldo_mov = line.total or 0.00
            ws.write(7 + num, 9, saldo_mov if saldo_mov else 0.00, data_style)
            ws.write(7 + num, 10, line.debe_usd if line.debe_usd else 0.00, data_style)
            ws.write(7 + num,11, line.haber_usd if line.haber_usd else 0.00, data_style)
            saldo_mov_usd =line.total_usd or 0.00
            ws.write(7 + num, 12, saldo_mov_usd if saldo_mov_usd else 0.00, data_style)
            ws.write(7 + num, 13, '' if line.name in ('Saldo Inicial', 'Saldo Final') else (line.rate_pe or 0.00), data_style)

        ws.set_column('A:N', 30)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            inicio = '{0}{1:02d}{2:02d}'.format(self.date_from.year, self.date_from.month, self.date_from.day)
            fin = '{0}{1:02d}{2:02d}'.format(self.date_to.year, self.date_to.month, self.date_to.day)
            filename_field = 'Libro auxiliar {0} {1}'.format(inicio, fin)

            if temporal_id:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=archivo.temporal'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            temporal_id.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')


class LibroAuxiliarLine(models.Model):
    _name = 'libro.auxiliar.line'
    _order = 'sequence'
    _description = 'Detalle de registro diario'

    libro_auxiliar_id = fields.Many2one(comodel_name='libro.auxiliar')
    move_line_id = fields.Many2one(
        comodel_name='account.move.line',
        string='Cuenta contable',
    )
    comprobante = fields.Char(
        related='move_line_id.move_id.name',
        string='Comprobante',
    )
    fecha = fields.Date(string='Fecha')
    name = fields.Char(string='Descripción')
    account_id = fields.Many2one(
        comodel_name='account.account',
        string='Cuenta contable',
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Denominación',
    )
    debe = fields.Monetary(string='Debe')
    haber = fields.Monetary(string='Haber')
    total = fields.Monetary(string='Total')
    debe_usd = fields.Monetary(string='Debe')
    haber_usd = fields.Monetary(string='Haber')
    total_usd = fields.Monetary(string='Total')
    rate_pe = fields.Monetary(string='T.C')

    sequence = fields.Integer(string='Secuencia')
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Nombre',
        related='move_line_id.partner_id'
    )
    vat = fields.Char(
        related='move_line_id.partner_id.vat',
        string='RUC'
    )
    centro_costo_id = fields.Many2one(
        related='move_line_id.move_id.centro_costo_id',
        string='CC SCC',
    )