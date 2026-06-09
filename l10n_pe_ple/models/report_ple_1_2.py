# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import dateutil.relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date


class ReportPle12(models.Model):
    _name = 'report.ple.1.2'
    _description = 'FORMATO 1.2: LIBRO CAJA Y BANCOS - DETALLE DE LOS MOVIMIENTOS DE LA CUENTA CORRIENTE'

    name = fields.Char(
        string='Nombre',
        default='/',
    )
    date_from = fields.Date(string='Fecha Desde')
    date_to = fields.Date(
        string='Fecha Hasta',
        compute="_compute_date",
        store=True,
    )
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
        comodel_name='report.ple.1.2.line',
        inverse_name='ple_id',
        string='Detalle del libro',
        readonly=True,
    )
    journal_id = fields.Many2one(
        comodel_name='account.journal',
        string='Caja / Banco',
        domain="[('company_id', '=', company_id), ('type', 'in', ('cash', 'bank'))]",
    )

    @api.depends("date_from")
    def _compute_date(self):
        if self.date_from:
            fir_date = self.date_from.replace(day=1)
            d2 = fir_date + dateutil.relativedelta.relativedelta(months=1)
            last_day = d2 - dateutil.relativedelta.relativedelta(days=1)
            self.date_to = last_day
        else:
            self.date_to = False
        return

    @api.model
    def action_create_ple_config(self):
        for line in self.env['res.company'].search([]):
            ple_configuration_id = self.env['ple.configuration'].search([
                ('company_id', '=', line.id),
                ('report_type', '=', '1.2'),
            ])
            if not ple_configuration_id:
                self.env['ple.configuration'].create({
                    'company_id': line.id,
                    'report_type': '1.2',
                })
            else:
                if len(ple_configuration_id) > 1:
                    raise UserError('No puede haber más de una configuración para el PLE 1.2')

    @api.model
    def create(self, vals):
        res = super(ReportPle12, self).create(vals)
        res.update({'name': self.env['ir.sequence'].next_by_code(self._name)})
        return res

    def generar(self):
        ple_configuration_id = self.env['ple.configuration'].search([
            ('company_id', '=', self.env.company.id),
            ('report_type', '=', '1.2'),
        ])
        if not ple_configuration_id:
            raise UserError('No existe configuración para el libro 1.2')

        move_line_ids = self.env['account.move.line'].search([
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted'),
            ('account_id', 'in', ple_configuration_id.accounts_ids.ids),
            ('company_id', '=', self.company_id.id),
            ('currency_id', '=', self.currency_id.id),
            ('move_id.journal_id', '=', self.journal_id.id),
        ])
        self.line_ids.unlink()
        lineas = []
        sequence = 1
        for account_id in move_line_ids.mapped('account_id'):
            move_line_inicial_ids = self.env['account.move.line'].search([
                ('date', '<', self.date_from),
                ('move_id.state', '=', 'posted'),
                ('account_id', '=', account_id.id),
                ('company_id', '=', self.company_id.id),
                ('currency_id', '=', self.currency_id.id),
                ('move_id.journal_id', '=', self.journal_id.id),
            ])
            debe = sum(move_line_inicial_ids.mapped('debit'))
            haber = sum(move_line_inicial_ids.mapped('credit'))
            saldo = haber - debe
            lineas.append((0, 0, {
                'move_line_id': False,
                'correlativo': False,
                'fecha': False,
                'medio_pago': False,
                'name': 'Saldo Inicial',
                'partner_id': False,
                'ref': False,
                'account_id': account_id.id,
                'currency_id': self.currency_id.id,
                'debe': debe,
                'haber': haber,
                'sequence': sequence,
                'saldo': saldo,
            }))
            sequence += 1
            for move_line_id in move_line_ids.filtered(lambda x: x.account_id == account_id).sorted(lambda x: x.date):
                debe += move_line_id.debit
                haber += move_line_id.credit
                saldo = saldo + (move_line_id.credit - move_line_id.debit)
                lineas.append((0, 0, {
                    'move_line_id': move_line_id.id,
                    'correlativo': move_line_id.move_id.name,
                    'fecha': move_line_id.date,
                    'medio_pago': 'Depósito en cuenta',
                    'name': move_line_id.name,
                    'partner_id': move_line_id.partner_id.id,
                    'ref': move_line_id.ref,
                    'account_id': account_id.id,
                    'currency_id': self.currency_id.id,
                    'debe': move_line_id.debit,
                    'haber': move_line_id.credit,
                    'sequence': sequence,
                    'saldo': saldo,
                }))
                sequence += 1
            lineas.append((0, 0, {
                'move_line_id': False,
                'correlativo': False,
                'fecha': False,
                'medio_pago': False,
                'name': 'Saldo Final',
                'partner_id': False,
                'ref': False,
                'account_id': account_id.id,
                'currency_id': self.currency_id.id,
                'debe': debe,
                'haber': haber,
                'sequence': sequence,
                'saldo': saldo,
            }))
        self.write({'line_ids': lineas})

    def descargar_excel(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 11,
            'bold': True,
            'bg_color': '#D9D9D9',
            'align': 'center',
        })
        subtitulo_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 10,
            'bold': True,
        })
        cabecera_style = wb.add_format({
            'font_name': 'Calibri',
            'font_color': '#FFFFFF',
            'bg_color': '#394746',
            'bold': True,
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True,
            'border_color': '#FFFFFF',
        })
        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
            'border': 1,
        })
        data_style = wb.add_format({
            'border': 1,
            'num_format': '#,##0.00',
        })

        tipo_cambio_ini = round(self.env['res.currency.rate'].search([
            ('currency_id', '=', self.env.ref('base.USD').id),
            ('name', '<=', self.date_from),
        ], order='name desc', limit=1).rate_pe,3)

        tipo_cambio_fin = round(self.env['res.currency.rate'].search([
            ('currency_id', '=', self.env.ref('base.USD').id),
            ('name', '<=', self.date_to),
        ], order='name desc', limit=1).rate_pe,3)



        ws.merge_range('A2:M2', 'FORMATO 1.2: "LIBRO CAJA Y BANCOS - DETALLE DE LOS MOVIMIENTOS DE LA CUENTA CORRIENTE"', titulo_style)
        ws.write(2, 0, 'PERÍODO:', subtitulo_style)
        ws.write(2, 1, '{0} AL {1}'.format(format_date(self.env, fields.Date.to_string(self.date_from)), format_date(self.env, fields.Date.to_string(self.date_to))), subtitulo_style)
        ws.write(3, 0, 'RUC:', subtitulo_style)
        ws.write(3, 1, self.env.company.partner_id.vat, subtitulo_style)
        ws.write(4, 0, 'APELLIDOS Y NOMBRES, DENOMINACIÓN O RAZÓN SOCIAL:', subtitulo_style)
        ws.write(4, 3, self.env.company.name, subtitulo_style)
        ws.write(5, 0, 'ENTIDAD FINANCIERA:', subtitulo_style)
        ws.write(5, 2, '', subtitulo_style)
        ws.write(6, 0, 'CÓDIGO DE LA CUENTA CORRIENTE:', subtitulo_style)
        ws.write(6, 2, '', subtitulo_style)

        ws.merge_range('A9:A10', 'Nº CORRELA. DEL REGI. O CÓD. UNICO DE LA OPERA.', cabecera_style)
        ws.merge_range('B9:B10', 'FECHA DE LA OPERACIÓN', cabecera_style)
        ws.merge_range('C9:F9', 'OPERACIONES BANCARIAS', cabecera_style)
        ws.merge_range('G9:H9', 'CUENTA CONTABLE ASOCIADA', cabecera_style)
        ws.merge_range('I9:M9', 'SALDOS Y MOVIMIENTOS', cabecera_style)
        ws.write(9, 2, 'MEDIO DE PAGO', cabecera_style)
        ws.write(9, 3, 'DESCRIPCIÓN DE LA OPERACIÓN', cabecera_style)
        ws.write(9, 4, 'APELLIDOS Y NOMBRES, DENOMINACIÓN O RAZÓN SOCIAL', cabecera_style)
        ws.write(9, 5, 'NÚMERO DE TRANSACCIÓN BANCARIA, DE DOCUMENTO SUSTENTATORIO O DE CONTROL INTERNO DE LA OPERACIÓN', cabecera_style)
        ws.write(9, 6, 'CÓDIGO', cabecera_style)
        ws.write(9, 7, 'DENOMINACIÓN', cabecera_style)
        ws.write(9, 8, 'DEUDOR S/', cabecera_style)
        ws.write(9, 9, 'ACREEDOR S/', cabecera_style)
        ws.write(9, 10, 'DEUDOR $', cabecera_style)
        ws.write(9, 11, 'ACREEDOR $', cabecera_style)
        ws.write(9, 12, 'T.C.', cabecera_style)

        # Variables acumuladoras para los totales
        total_debe = 0
        total_haber = 0
        # Variables acumuladoras para los totales
        total_debe_ini = 0
        total_haber_ini = 0

        for num, line in enumerate(self.line_ids):
            tipo_cambio = self.env['res.currency.rate'].search([
                ('currency_id', '=', self.env.ref('base.USD').id),
                ('name', '<=', line.fecha),
            ], order='name desc', limit=1).rate_pe

            # Asegurarse de que tipo_cambio no sea 0 o None
            if not tipo_cambio or tipo_cambio == 0:
                tipo_cambio = 1  # Usar un valor por defecto (1) o manejar según la lógica requerida

            tipo_cambio = round(tipo_cambio, 3)

            ws.write(10 + num, 0, line.correlativo if line.correlativo else '', data_style)
            ws.write(10 + num, 1, line.fecha if line.fecha else '', fch_style)
            ws.write(10 + num, 2, line.medio_pago if line.medio_pago else '', data_style)
            ws.write(10 + num, 3, line.name, data_style)
            ws.write(10 + num, 4, line.partner_id.name if line.partner_id else '', data_style)
            ws.write(10 + num, 5, line.ref if line.ref else '', data_style)
            ws.write(10 + num, 6, line.account_id.name, data_style)
            ws.write(10 + num, 7, line.currency_id.name, data_style)
            ws.write(10 + num, 8, line.debe, data_style)
            ws.write(10 + num, 9, line.haber, data_style)
            # Sumar los valores de debe y haber si line.name es 'Saldo Final'
            if line.name not in ['Saldo Final', 'Saldo Inicial']:
                total_debe += (line.debe / tipo_cambio)
                total_haber += (line.haber / tipo_cambio)

            if line.name == 'Saldo Inicial':
                total_debe_ini = (line.debe / tipo_cambio_ini)
                total_haber_ini = (line.haber / tipo_cambio_ini)

            ws.write(10 + num, 10, (line.debe / tipo_cambio_ini) if line.name == 'Saldo Inicial' else ((total_debe + total_debe_ini) if line.name == 'Saldo Final' else (line.debe / tipo_cambio)), data_style)
            ws.write(10 + num, 11, (line.haber / tipo_cambio_ini) if line.name == 'Saldo Inicial' else ((total_haber + total_haber_ini) if line.name == 'Saldo Final' else (line.haber / tipo_cambio)), data_style)
            ws.write(10 + num, 12, '' if line.name == 'Saldo Inicial' else ('' if line.name == 'Saldo Final' else tipo_cambio), data_style)


        ws.set_column('A:A', 15)
        ws.set_column('B:B', 12)
        ws.set_column('C:C', 11)
        ws.set_column('D:D', 30)
        ws.set_column('E:E', 26)
        ws.set_column('F:F', 21)
        ws.set_column('G:G', 11)
        ws.set_column('H:H', 34)
        ws.set_column('I:M', 12)

        ws.set_row(8, 24)
        ws.set_row(9, 117)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            inicio = '{0}{1:02d}{2:02d}'.format(self.date_from.year, self.date_from.month, self.date_from.day)
            fin = '{0}{1:02d}{2:02d}'.format(self.date_to.year, self.date_to.month, self.date_to.day)
            filename_field = 'PLE_1_2_{0}_{1}'.format(inicio, fin)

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


class ReportPle12Line(models.Model):
    _name = 'report.ple.1.2.line'
    _order = 'sequence'
    _description = 'Detalle de registro diario'

    ple_id = fields.Many2one(comodel_name='report.ple.1.2')
    move_line_id = fields.Many2one(
        comodel_name='account.move.line',
        string='Cuenta contable',
    )
    correlativo = fields.Char(string='Correlativo')
    fecha = fields.Date(string='Fecha')
    medio_pago = fields.Char(string='Medio de pago')
    name = fields.Char(string='Descripción')
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Nombre / Razon social',
    )
    ref = fields.Char(string='Transacción bancaria')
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
    saldo = fields.Monetary(string='Saldo')
    sequence = fields.Integer(string='Secuencia')
