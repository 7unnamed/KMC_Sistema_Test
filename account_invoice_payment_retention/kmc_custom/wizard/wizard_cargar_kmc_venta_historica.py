# -*- coding: utf-8 -*-

import base64
import xlrd
import dateutil.parser

from odoo import fields, models
from odoo.exceptions import UserError


class WizardCargarKmcVentaHistorica(models.TransientModel):
    _name = 'wizard.cargar.kmc.venta.historica'

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')

    def descargar_plantilla(self):
        url = 'kmc_custom/static/plantillas/Plantilla_venta_historica.xlsx'
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': url,
        }

    def cargar_venta_historica(self):
        if not self.archivo:
            raise UserError('Debe subir un archivo Excel.')
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel')
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)

        data = []
        for fila in range(7, worksheet.nrows):
            numero_comprobante = worksheet.cell(fila, 1).value
            if numero_comprobante:
                comprobante = worksheet.cell(fila, 0).value
                if comprobante:
                    comprobante = ' '.join(comprobante.split())

                fecha = worksheet.cell(fila, 2).value
                if isinstance(fecha, str):
                    fecha = ' '.join(fecha.split())
                    fecha = dateutil.parser.parse(fecha).date()
                else:
                    fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()

                fecha_vencimiento = worksheet.cell(fila, 3).value
                if isinstance(fecha_vencimiento, str):
                    fecha_vencimiento = ' '.join(fecha_vencimiento.split())
                    fecha_vencimiento = dateutil.parser.parse(fecha_vencimiento).date()
                else:
                    fecha_vencimiento = xlrd.xldate_as_datetime(fecha_vencimiento, wb.datemode).date()

                tipo_comprobante = worksheet.cell(fila, 4).value
                if isinstance(tipo_comprobante, float):
                    tipo_comprobante = str(int(tipo_comprobante))
                elif isinstance(tipo_comprobante, str):
                    tipo_comprobante = ' '.join(tipo_comprobante.split())

                serie_comprobante = worksheet.cell(fila, 5).value
                if isinstance(serie_comprobante, str):
                    serie_comprobante = ' '.join(serie_comprobante.split())

                if type(numero_comprobante) == float:
                    numero_comprobante = str(int(numero_comprobante))

                tipo_documento = worksheet.cell(fila, 7).value
                if isinstance(tipo_documento, float):
                    tipo_documento = str(int(tipo_documento))
                elif isinstance(tipo_documento, str):
                    tipo_documento = ' '.join(tipo_documento.split())

                numero_documento = worksheet.cell(fila, 8).value
                if isinstance(numero_documento, float):
                    numero_documento = str(int(numero_documento))
                elif isinstance(numero_documento, str):
                    numero_documento = ' '.join(numero_documento.split())

                nombre = worksheet.cell(fila, 9).value
                if isinstance(nombre, str):
                    nombre = ' '.join(nombre.split())

                exportacion = worksheet.cell(fila, 10).value
                if isinstance(exportacion, str):
                    exportacion = ' '.join(exportacion.split())
                    if not exportacion:
                        exportacion = 0

                base_imponible = worksheet.cell(fila, 11).value
                if isinstance(base_imponible, str):
                    base_imponible = ' '.join(base_imponible.split())
                    if not base_imponible:
                        base_imponible = 0

                exonerada = worksheet.cell(fila, 12).value
                if isinstance(exonerada, str):
                    exonerada = ' '.join(exonerada.split())
                    if not exonerada:
                        exonerada = 0

                inafecta = worksheet.cell(fila, 13).value
                if isinstance(inafecta, str):
                    inafecta = ' '.join(inafecta.split())
                    if not inafecta:
                        inafecta = 0

                isc = worksheet.cell(fila, 14).value
                if isinstance(isc, str):
                    isc = ' '.join(isc.split())
                    if not isc:
                        isc = 0

                igv = worksheet.cell(fila, 15).value
                if isinstance(igv, str):
                    igv = ' '.join(igv.split())
                    if not igv:
                        igv = 0

                icbp = worksheet.cell(fila, 16).value
                if isinstance(icbp, str):
                    icbp = ' '.join(icbp.split())
                    if not icbp:
                        icbp = 0

                otro_tributo = worksheet.cell(fila, 17).value
                if isinstance(otro_tributo, str):
                    otro_tributo = ' '.join(otro_tributo.split())
                    if not otro_tributo:
                        otro_tributo = 0

                total = worksheet.cell(fila, 18).value
                if isinstance(total, str):
                    total = ' '.join(total.split())
                    if not total:
                        total = 0

                base_ref = worksheet.cell(fila, 19).value
                if isinstance(base_ref, str):
                    base_ref = ' '.join(base_ref.split())
                    if not base_ref:
                        base_ref = 0

                tipo_cambio = worksheet.cell(fila, 20).value
                if isinstance(tipo_cambio, str):
                    tipo_cambio = ' '.join(tipo_cambio.split())
                    if not tipo_cambio:
                        tipo_cambio = 0

                t_extranjera = worksheet.cell(fila, 21).value
                if isinstance(t_extranjera, str):
                    t_extranjera = ' '.join(t_extranjera.split())
                    if not t_extranjera:
                        t_extranjera = 0

                fch_original = worksheet.cell(fila, 22).value
                if isinstance(fch_original, str):
                    fch_original = ' '.join(fch_original.split())
                    if fch_original != '0000/00/00':
                        fch_original = dateutil.parser.parse(fch_original).date()
                    else:
                        fch_original = False
                else:
                    fch_original = xlrd.xldate_as_datetime(fch_original, wb.datemode).date()
                if fch_original and fch_original.year < 2000:
                    fch_original = False

                tipo_original = worksheet.cell(fila, 23).value
                if isinstance(tipo_original, float):
                    tipo_original = str(int(tipo_original))
                elif isinstance(tipo_original, str):
                    tipo_original = ' '.join(tipo_original.split())

                serie_original = worksheet.cell(fila, 24).value
                if isinstance(serie_original, str):
                    serie_original = ' '.join(serie_original.split())

                pago_original = worksheet.cell(fila, 25).value
                if isinstance(pago_original, float):
                    pago_original = str(int(pago_original))
                elif isinstance(pago_original, str):
                    pago_original = ' '.join(pago_original.split())

                data.append({
                    'comprobante': comprobante,
                    'fecha': fecha,
                    'fecha_vencimiento': fecha_vencimiento,
                    'tipo_comprobante': tipo_comprobante,
                    'serie_comprobante': serie_comprobante,
                    'numero_comprobante': numero_comprobante,
                    'tipo_documento': tipo_documento,
                    'numero_documento': numero_documento,
                    'nombre': nombre,
                    'exportacion': exportacion,
                    'base_imponible': base_imponible,
                    'exonerada': exonerada,
                    'inafecta': inafecta,
                    'isc': isc,
                    'igv': igv,
                    'icbp': icbp,
                    'otro_tributo': otro_tributo,
                    'total': total,
                    'base_ref': base_ref,
                    'tipo_cambio': tipo_cambio,
                    't_extranjera': t_extranjera,
                    'fch_original': fch_original,
                    'tipo_original': tipo_original,
                    'serie_original': serie_original,
                    'pago_original': pago_original,
                })

        self.env['kmc.venta.historica'].create(data)
        return self.env['ir.actions.actions']._for_xml_id('kmc_custom.kmc_venta_historica_open_action')
