# -*- coding: utf-8 -*-

import base64
import xlrd
import dateutil.parser

from odoo import fields, models
from odoo.exceptions import UserError


class WizardCargarKmcFacturaHistorica(models.TransientModel):
    _name = 'wizard.cargar.kmc.factura.historica'

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')

    def descargar_plantilla(self):
        url = 'kmc_custom/static/plantillas/Plantilla_factura_historica.xlsx'
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': url,
        }

    def cargar_factura_historica(self):
        if not self.archivo:
            raise UserError('Debe subir un archivo Excel.')
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel')
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)

        data = []
        for fila in range(2, worksheet.nrows):
            ruc = worksheet.cell(fila, 1).value
            if ruc:
                if isinstance(ruc, float):
                    ruc = str(int(ruc))
                elif isinstance(ruc, str):
                    ruc = ' '.join(ruc.split())
                partner_id = self.env['res.partner'].search([
                    ('vat', '=', ruc),
                    ('es_cliente', '=', True),
                    ('type', '=', 'contact'),
                ])
                if not partner_id:
                    raise UserError('No se encontró registrado un cliente con el RUC: {0}'.format(ruc))
                if len(partner_id) > 1:
                    raise UserError('Se encontró más de 1 cliente con el RUC: {0}'.format(ruc))

                comprobante = worksheet.cell(fila, 2).value
                if comprobante:
                    comprobante = ' '.join(comprobante.split())

                fecha = worksheet.cell(fila, 3).value
                if isinstance(fecha, str):
                    fecha = ' '.join(fecha.split())
                    fecha = dateutil.parser.parse(fecha).date()
                else:
                    fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()

                fecha_vencimiento = worksheet.cell(fila, 4).value
                if isinstance(fecha_vencimiento, str):
                    fecha_vencimiento = ' '.join(fecha_vencimiento.split())
                    fecha_vencimiento = dateutil.parser.parse(fecha_vencimiento).date()
                else:
                    fecha_vencimiento = xlrd.xldate_as_datetime(fecha_vencimiento, wb.datemode).date()

                saldo = worksheet.cell(fila, 5).value

                data.append({
                    'partner_id': partner_id.id,
                    'comprobante': comprobante,
                    'fecha': fecha,
                    'fecha_vencimiento': fecha_vencimiento,
                    'saldo': saldo,
                })

        self.env['kmc.factura.historica'].create(data)
        return self.env['ir.actions.actions']._for_xml_id('kmc_custom.kmc_factura_historica_open_action')
