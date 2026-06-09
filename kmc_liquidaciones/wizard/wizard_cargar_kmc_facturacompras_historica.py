# -*- coding: utf-8 -*-

import base64
import xlrd
import dateutil.parser
from odoo import fields, models
from odoo.exceptions import UserError


class WizardCargarFacturaComprasHistorica(models.TransientModel):
    _name = 'wizard.cargar.kmc.facturacomprascompras.historica'
    _description = 'Wizard para cargar facturas históricas'

    archivo = fields.Binary(string='Archivo (*.xls, *.xlsx)', required=True)
    archivo_filename = fields.Char(string='Nombre del archivo')

    def descargar_plantilla(self):
        # Define la URL donde se encuentra tu plantilla
        url = '/kmc_liquidaciones/static/plantillas/Plantilla_facturacompras_historica.xlsx'
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': url,
        }

    def cargar_facturas_historicas(self):
        # Validación de archivo
        if not self.archivo:
            raise UserError('Debe subir un archivo Excel.')
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo Excel (*.xls, *.xlsx)')

        # Decodificar archivo
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)

        # Procesar datos
        data = []
        for fila in range(1, worksheet.nrows):  # Asumiendo que la primera fila es de encabezados
            fecha = worksheet.cell(fila, 0).value
            if fecha:
                fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()

            ruc = worksheet.cell(fila, 1).value
            if isinstance(ruc, float):
                ruc = str(int(ruc))
            elif isinstance(ruc, str):
                ruc = ruc.strip()

            partner = self.env['res.partner'].search([('vat', '=', ruc)], limit=1)
            if not partner:
                raise UserError(f'No se encontró un proveedor con el RUC: {ruc}')

            nombre_comprobante = worksheet.cell(fila, 2).value.strip()
            importe = worksheet.cell(fila, 4).value
            factura_modificada = worksheet.cell(fila, 5).value.strip() if worksheet.cell(fila, 5).value else ''
            descripcion = worksheet.cell(fila, 6).value.strip() if worksheet.cell(fila, 6).value else '-'

            # Agregar datos al batch
            data.append({
                'fecha': fecha,
                'partner_id': partner.id,
                'comprobante': nombre_comprobante,
                'saldo': importe,
                'factura_modificada': factura_modificada,
                'descripcion': descripcion,
            })

        # Crear registros en el modelo
        self.env['kmc.facturacompras.historica'].create(data)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'kmc.facturacompras.historica',
            'view_mode': 'tree,form',
            'name': 'Facturas Compras Históricas',
        }
