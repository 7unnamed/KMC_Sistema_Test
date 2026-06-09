# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64
import dateutil.relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date


class ReportPle51(models.Model):
    _name = 'report.ple.5.1'
    _description = 'FORMATO 5.1: LIBRO DIARIO'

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
        comodel_name='report.ple.5.1.line',
        inverse_name='ple_id',
        string='Detalle del libro',
        readonly=True,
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
                ('report_type', '=', '5.1'),
            ])
            if not ple_configuration_id:
                self.env['ple.configuration'].create({
                    'company_id': line.id,
                    'report_type': '5.1',
                })
            else:
                if len(ple_configuration_id) > 1:
                    raise UserError('No puede haber más de una configuración para el PLE 5.1')

    @api.model
    def create(self, vals):
        res = super(ReportPle51, self).create(vals)
        res.update({'name': self.env['ir.sequence'].next_by_code(self._name)})
        return res

    def generar(self):
        ple_configuration_id = self.env['ple.configuration'].search([
            ('company_id', '=', self.env.company.id),
            ('report_type', '=', '5.1'),
        ])
        if not ple_configuration_id:
            raise UserError('No existe configuración para el libro 5.1')

        move_line_ids = self.env['account.move.line'].search([
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('move_id.state', '=', 'posted'),
            ('account_id', 'in', ple_configuration_id.accounts_ids.ids),
            ('company_id', '=', self.company_id.id),
            ('currency_id', '=', self.currency_id.id),
        ])
        self.line_ids.unlink()
        lineas = []
        sequence = 1
        contador = 1000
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
            # lineas.append((0, 0, {
            #     'move_line_id': False,
            #     'correlativo': False,
            #     'fecha': False,
            #     'name': 'Saldo Inicial',
            #     'account_id': account_id.id,
            #     'currency_id': self.currency_id.id,
            #     'debe': debe,
            #     'haber': haber,
            #     'sequence': sequence,
            #     'codigo_libro': False,
            #     'num_correlativo': False,
            #     'num_documento': False,
            # }))
            # sequence += 1
            for num, move_line_id in enumerate(move_line_ids.filtered(lambda x: x.account_id == account_id).sorted(lambda x: x.date)):
                debe += move_line_id.debit
                haber += move_line_id.credit
                lineas.append((0, 0, {
                    'move_line_id': move_line_id.id,
                    'correlativo': 'DG{0}'.format(contador),
                    'fecha': move_line_id.date,
                    'name': move_line_id.name,
                    'account_id': account_id.id,
                    'currency_id': self.currency_id.id,
                    'debe': move_line_id.debit,
                    'haber': move_line_id.credit,
                    'sequence': sequence,
                    'codigo_libro': account_id.catalogo_ple_08_id.code,
                    'num_correlativo': move_line_id.move_id.name,
                    'num_documento': move_line_id.ref if move_line_id.ref else move_line_id.move_id.name,
                }))
                sequence += 1
                contador += 1
            # lineas.append((0, 0, {
            #     'move_line_id': False,
            #     'correlativo': False,
            #     'fecha': False,
            #     'name': 'Saldo Final',
            #     'account_id': account_id.id,
            #     'currency_id': self.currency_id.id,
            #     'debe': debe,
            #     'haber': haber,
            #     'sequence': sequence,
            #     'codigo_libro': False,
            #     'num_correlativo': False,
            #     'num_documento': False,
            # }))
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

        ws.merge_range('A2:G2', 'FORMATO 5.1: "LIBRO DIARIO"', titulo_style)
        ws.write(2, 0, 'PERÍODO:', subtitulo_style)
        ws.write(2, 1, '{0} AL {1}'.format(format_date(self.env, fields.Date.to_string(self.date_from)), format_date(self.env, fields.Date.to_string(self.date_to))), subtitulo_style)
        ws.write(3, 0, 'RUC:', subtitulo_style)
        ws.write(3, 1, self.env.company.partner_id.vat, subtitulo_style)
        ws.write(4, 0, 'APELLIDOS Y NOMBRES, DENOMINACIÓN O RAZÓN SOCIAL:', subtitulo_style)
        ws.write(4, 3, self.env.company.name, subtitulo_style)

        ws.merge_range('A7:A8', 'Nº CORRELA. DEL REGI. O CÓD. UNICO DE LA OPERA.', cabecera_style)
        ws.merge_range('B7:B8', 'FECHA DE LA OPERACIÓN', cabecera_style)
        ws.merge_range('C7:C8', 'DESCRIPCIÓN DE LA OPERACIÓN', cabecera_style)
        ws.merge_range('D7:F7', 'REFERENCIA DE LA OPERACIÓN', cabecera_style)
        ws.write(7, 3, 'CÓDIGO DEL LIBRO', cabecera_style)
        ws.write(7, 4, 'NÚMERO CORRELATIVO', cabecera_style)
        ws.write(7, 5, 'NÚMERO DEL DOCUMENTO', cabecera_style)
        ws.merge_range('G7:H7', 'CUENTA CONTABLE ASOCIADA A LA OPERACIÓN', cabecera_style)
        ws.write(7, 6, 'CÓDIGO', cabecera_style)
        ws.write(7, 7, 'DENOMINACIÓN', cabecera_style)
        ws.merge_range('I7:J7', 'MOVIMIENTO', cabecera_style)
        ws.write(7, 8, 'DEBE', cabecera_style)
        ws.write(7, 9, 'HABER', cabecera_style)

        for num, line in enumerate(self.line_ids):
            ws.write(8 + num, 0, line.correlativo if line.correlativo else '', data_style)
            ws.write(8 + num, 1, line.fecha if line.fecha else '', fch_style)
            ws.write(8 + num, 2, line.name, data_style)
            ws.write(8 + num, 3, line.codigo_libro if line.codigo_libro else '', data_style)
            ws.write(8 + num, 4, line.num_correlativo if line.num_correlativo else '', data_style)
            ws.write(8 + num, 5, line.num_documento if line.num_documento else '', data_style)
            ws.write(8 + num, 6, line.account_id.name, data_style)
            ws.write(8 + num, 7, line.currency_id.name, data_style)
            ws.write(8 + num, 8, line.debe, data_style)
            ws.write(8 + num, 9, line.haber, data_style)

        ws.set_column('A:A', 14)
        ws.set_column('B:B', 12)
        ws.set_column('C:C', 90)
        ws.set_column('D:D', 9)
        ws.set_column('E:F', 14)
        ws.set_column('G:H', 32)
        ws.set_column('I:J', 14)

        ws.set_row(6, 30)
        ws.set_row(7, 70)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            inicio = '{0}{1:02d}{2:02d}'.format(self.date_from.year, self.date_from.month, self.date_from.day)
            fin = '{0}{1:02d}{2:02d}'.format(self.date_to.year, self.date_to.month, self.date_to.day)
            filename_field = 'PLE_5_1_{0}_{1}'.format(inicio, fin)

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


class ReportPle51Line(models.Model):
    _name = 'report.ple.5.1.line'
    _order = 'sequence'
    _description = 'Detalle de registro diario'

    ple_id = fields.Many2one(comodel_name='report.ple.5.1')
    move_line_id = fields.Many2one(
        comodel_name='account.move.line',
        string='Cuenta contable',
    )
    correlativo = fields.Char(string='Correlativo')
    fecha = fields.Date(string='Fecha')
    name = fields.Char(string='Descripción')
    codigo_libro = fields.Char(string='Código libro')
    num_correlativo = fields.Char(string='Núm. correlativo')
    num_documento = fields.Char(string='Núm. documento')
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
    sequence = fields.Integer(string='Secuencia')


