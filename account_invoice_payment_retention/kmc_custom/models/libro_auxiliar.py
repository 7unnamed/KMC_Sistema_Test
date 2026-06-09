# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from datetime import datetime

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date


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
        domain="[('company_id', '=', company_id)]",
    )

    def generar(self):
        domain = [
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted'),
            ('company_id', '=', self.company_id.id),
            ('currency_id', '=', self.currency_id.id),
        ]

        if self.tipo_cuenta == 'S':
            domain.append(
                ('account_id', 'in', self.account_ids.ids)
            )

        move_line_ids = self.env['account.move.line'].search(domain)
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
            ])
            debe = sum(move_line_inicial_ids.mapped('debit'))
            haber = sum(move_line_inicial_ids.mapped('credit'))
            total = haber - debe
            lineas.append((0, 0, {
                'move_line_id': False,
                'fecha': False,
                'name': 'Saldo Inicial',
                'account_id': account_id.id,
                'currency_id': self.currency_id.id,
                'debe': 0,
                'haber': 0,
                'total': total,
                'sequence': sequence,
            }))
            sequence += 1
            debe = 0
            haber = 0
            for move_line_id in move_line_ids.filtered(lambda x: x.account_id == account_id).sorted(lambda x: x.date):
                debe += move_line_id.debit
                haber += move_line_id.credit
                total = total - move_line_id.debit + move_line_id.credit
                lineas.append((0, 0, {
                    'move_line_id': move_line_id.id,
                    'fecha': move_line_id.date,
                    'name': move_line_id.name,
                    'account_id': account_id.id,
                    'currency_id': self.currency_id.id,
                    'debe': move_line_id.debit,
                    'haber': move_line_id.credit,
                    'total': total,
                    'sequence': sequence,
                }))
                sequence += 1
            lineas.append((0, 0, {
                'move_line_id': False,
                'fecha': False,
                'name': 'Saldo Final',
                'account_id': account_id.id,
                'currency_id': self.currency_id.id,
                'debe': debe,
                'haber': haber,
                'total': 0,
                'sequence': sequence,
            }))
        self.write({'line_ids': lineas})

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
        ws.merge_range('A1:J1', 'Siigo - {0}'.format(self.company_id.name), subtitulo_style)
        ws.merge_range('A2:J2', 'LIBRO AUXILIAR', titulo_style)
        ws.merge_range('A3:J3', 'DEL {0} AL {1}'.format(
            format_date(self.env, fields.Date.to_string(self.date_from)),
            format_date(self.env, fields.Date.to_string(self.date_to)),
        ), titulo_style)
        ws.merge_range('A4:J4', 'Procesado en: {0}'.format(
            fch_actual_str
        ), subtitulo_style)
        ws.write(6, 0, 'CUENTA', subtitulo_style)
        ws.write(6, 1, 'COMPROBANTE', subtitulo_style)
        ws.write(6, 2, 'FECHA', subtitulo_style)
        ws.write(6, 3, 'RUC', subtitulo_style)
        ws.write(6, 4, 'NOMBRE', subtitulo_style)
        ws.write(6, 5, 'DESCRIPCION', subtitulo_style)
        ws.write(6, 6, 'CC SCC', subtitulo_style)
        ws.write(6, 7, 'DEBITOS', subtitulo_style)
        ws.write(6, 8, 'CREDITOS', subtitulo_style)
        ws.write(6, 9, 'SALDO MOV.', subtitulo_style)

        for num, line in enumerate(self.line_ids):
            ws.write(7 + num, 0, line.account_id.display_name if line.account_id.display_name else '')
            ws.write(7 + num, 1, line.comprobante if line.comprobante else '')
            ws.write(7 + num, 2, line.fecha if line.fecha else '', fch_style)
            ws.write(7 + num, 3, line.move_line_id.partner_id.vat if line.move_line_id.partner_id.vat else '')
            ws.write(7 + num, 4, line.move_line_id.partner_id.name if line.move_line_id.partner_id.name else '')
            ws.write(7 + num, 5, line.name if line.name else '')
            ws.write(7 + num, 6, line.move_line_id.move_id.centro_costo_id.name if line.move_line_id.move_id.centro_costo_id.name else '')
            ws.write(7 + num, 7, line.debe if line.debe else '', data_style)
            ws.write(7 + num, 8, line.haber if line.haber else '', data_style)
            ws.write(7 + num, 9, line.total if line.total else '', data_style)

        ws.set_column('A:J', 30)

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
