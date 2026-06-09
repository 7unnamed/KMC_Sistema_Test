# -*- coding: utf-8 -*-

import io
import xlsxwriter
import base64

from datetime import time, datetime
from dateutil.relativedelta import relativedelta

from odoo import fields, models, api
from odoo.exceptions import UserError


class ControlDespachoFiltroWizard(models.TransientModel):
    _name = 'control.despacho.filtro.wizard'
    _description = 'Filtro para control de despacho'

    def _get_moviles(self):
        placas_consolidadas = []
        picking_ids = self.env['stock.picking'].search([
            ('l10n_pe_edi_picking_name', '!=', False),
            ('l10n_pe_edi_picking_carrier_license_plate', '!=', False),
        ])
        placas = picking_ids.mapped('l10n_pe_edi_picking_carrier_license_plate')
        placas = sorted(list(set(placas)))
        for placa in placas:
            placas_consolidadas.append((placa, placa))
        return placas_consolidadas

    fch_inicio = fields.Date(string='Fecha inicio')
    fch_fin = fields.Date(string='Fecha fin')
    movil = fields.Selection(
        selection=_get_moviles,
        string='Móvil',
    )

    def crear_control_despacho(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        titulo_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 12,
            'bold': True,
            'underline': True,
        })
        cabecera_style = wb.add_format({
            'font_name': 'Arial',
            'font_size': 8,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#F2F2F2',
            'text_wrap': True,
        })
        data_style = wb.add_format({
            'border': 1,
        })
        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
            'border': 1,
        })
        num_style = wb.add_format({
            'num_format': '#,##0.00',
            'border': 1,
        })

        ws.write(1, 1, 'CONTROL DIARIO DE DESPACHOS', titulo_style)
        ws.write(2, 1, 'FECHA RECEPCIÓN PEDIDO', cabecera_style)
        ws.write(2, 2, 'CLIENTE', cabecera_style)
        ws.write(2, 3, 'SUCURSAL', cabecera_style)
        ws.write(2, 4, 'N° DE PEDIDO', cabecera_style)
        ws.write(2, 5, 'FECHA DESPACHO', cabecera_style)
        ws.write(2, 6, 'FECHA DE CONFIRMACIÓN DE PEDIDO POR PARTE DE LOGÍSTICA', cabecera_style)
        ws.write(2, 7, 'LUGAR DE DESTINO', cabecera_style)
        ws.write(2, 8, 'CHOFER', cabecera_style)
        ws.write(2, 9, 'ACOMPAÑANTE', cabecera_style)
        ws.write(2, 10, 'PLACA', cabecera_style)
        ws.write(2, 11, 'STATUS DESPACHO', cabecera_style)
        ws.write(2, 12, 'DIGITADO POR', cabecera_style)
        ws.write(2, 13, 'N° GUÍA REMISIÓN', cabecera_style)
        ws.write(2, 14, 'N° FACTURA', cabecera_style)
        ws.write(2, 15, 'FORMA DE PAGO', cabecera_style)
        ws.write(2, 16, 'IMPORTE S/.', cabecera_style)
        ws.write(2, 17, 'ESTADO COBRANZA', cabecera_style)
        ws.write(2, 18, 'METODO DE PAGO', cabecera_style)
        ws.write(2, 19, 'FORMA DE PAGO', cabecera_style)

        fch_inicio = datetime.combine(self.fch_inicio, time(5, 0, 0))
        fch_fin = datetime.combine(self.fch_fin + relativedelta(days=1), time(5, 0, 0))

        dominio = [
            ('l10n_pe_edi_picking_name', '!=', False),
            ('date_done', '>=', fch_inicio),
            ('date_done', '<', fch_fin),
        ]
        if self.movil:
            dominio.append(('l10n_pe_edi_picking_carrier_license_plate', '=', self.movil))
        picking_ids = self.env['stock.picking'].search(dominio)

        for num, picking_id in enumerate(picking_ids):
            sale_id = picking_id.sale_id
            direccion_llegada = picking_id.l10n_pe_edi_picking_arrival_point_street if picking_id.l10n_pe_edi_picking_arrival_point_street else ''
            distrito_llegada = picking_id.l10n_pe_edi_picking_arrival_point_district_id.name if picking_id.l10n_pe_edi_picking_arrival_point_district_id else ''
            conductor = picking_id.l10n_pe_edi_picking_driver_name if picking_id.l10n_pe_edi_picking_driver_name else ''
            placa = picking_id.l10n_pe_edi_picking_carrier_license_plate if picking_id.l10n_pe_edi_picking_carrier_license_plate else ''
            estado = dict(picking_id._fields['state'].selection).get(picking_id.state)
            if estado == 'Done':
                estado = 'Preparado'
            digitador = ''
            factura = ''
            forma_pago = ''
            importe = ''
            cobranza = ''
            metodo_pago = ''
            kmc_forma_pago = ''
            if sale_id.partner_id.kmc_forma_pago:
                kmc_forma_pago = dict(sale_id.partner_id._fields['kmc_forma_pago'].selection).get(sale_id.partner_id.kmc_forma_pago)
            if sale_id.invoice_ids:
                invoice_id = sale_id.invoice_ids[0]
                digitador = invoice_id.create_uid.partner_id.name
                factura = invoice_id.name
                pago_id = self.env['account.payment'].search([]).filtered(
                    lambda o: invoice_id in o.reconciled_invoice_ids
                )
                if pago_id:
                    if len(pago_id) > 1:
                        pago_id = pago_id[0]
                    metodo_pago = pago_id.kmc_forma_pago
                forma_pago = invoice_id.tipo_forma_pago
                importe = invoice_id.amount_total
                cobranza = 'Pendiente' if invoice_id.amount_residual_signed else 'Cobrado'
            ws.write(3 + num, 1, sale_id.date_order.date() if sale_id else '', fch_style)
            ws.write(3 + num, 2, sale_id.partner_id.name, data_style)
            ws.write(3 + num, 3, sale_id.partner_shipping_id.name, data_style)
            ws.write(3 + num, 4, sale_id.name if sale_id else '', data_style)
            ws.write(3 + num, 5, fields.Datetime.context_timestamp(self, picking_id.create_date).date(), fch_style)
            ws.write(3 + num, 6, picking_id.date_done if picking_id.date_done else '', fch_style)
            ws.write(3 + num, 7, '{0} {1}'.format(direccion_llegada, distrito_llegada), data_style)
            ws.write(3 + num, 8, conductor, data_style)
            ws.write(3 + num, 9, picking_id.user_id.name if picking_id.user_id else '', data_style)
            ws.write(3 + num, 10, placa, data_style)
            ws.write(3 + num, 11, estado, data_style)
            ws.write(3 + num, 12, digitador, data_style)
            ws.write(3 + num, 13, picking_id.l10n_pe_edi_picking_name if picking_id.l10n_pe_edi_picking_name else '', data_style)
            ws.write(3 + num, 14, factura, data_style)
            ws.write(3 + num, 15, forma_pago, data_style)
            ws.write(3 + num, 16, importe, num_style)
            ws.write(3 + num, 17, cobranza, data_style)
            ws.write(3 + num, 18, metodo_pago if metodo_pago else '', data_style)
            ws.write(3 + num, 19, kmc_forma_pago, data_style)

        ws.set_row(2, 51)
        ws.set_column('A:A', 2)
        ws.set_column('B:B', 12)
        ws.set_column('C:D', 35)
        ws.set_column('E:G', 15)
        ws.set_column('H:J', 35)
        ws.set_column('K:T', 15)
        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Control despacho del {0} al {1}'.format(
                self.fch_inicio.strftime("%d-%m-%Y"),
                self.fch_fin.strftime("%d-%m-%Y"),
            )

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

