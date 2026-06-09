# -*- coding: utf-8 -*-
import base64
import xlrd
from odoo import fields, models, _
from odoo.exceptions import UserError
from datetime import datetime



class WizardCargarCompraHistorica(models.TransientModel):
    _name = 'wizard.cargar.kmc.compra.historica'
    _description = 'Cargar Historial de Compras'

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')


    def descargar_plantilla(self):
        url = 'kmc_compras/static/plantillas/Plantilla_compra_historica.xlsx'
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': url,
        }

    def cargar_compra_historica(self):
        """Carga datos desde un archivo Excel al modelo `kmc.compra.historica`."""
        if not self.archivo:
            raise UserError(_('Debe subir Excel de compras para continuar.'))

        # Validar que sea un archivo Excel
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel')
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        sheet = wb.sheet_by_index(0)
        # Obtener el datemode del libro de trabajo
        datemode = wb.datemode
        registros = []
        for fila in range(6, sheet.nrows):  # Comienza desde la fila 7
            try:
                registros.append({
                    'tipo': sheet.cell_value(fila, 0),
                    'numero': sheet.cell_value(fila, 1),
                    'descripcion': sheet.cell_value(fila, 2),
                    'numero_correlativo': sheet.cell_value(fila, 3),
                    'numero_documento': str(int(sheet.cell_value(fila, 4))).zfill(7)[:7],
                    'fecha_emision': self._parse_date(sheet.cell_value(fila, 5), datemode),
                    'fecha_vencimiento': self._parse_date(sheet.cell_value(fila, 6), datemode),
                    'tipo_comprobante': sheet.cell_value(fila, 7),
                    'serie_dependencia': sheet.cell_value(fila, 8),
                    'anio_emision_dua': sheet.cell_value(fila, 9),
                    'numero_comprobante': sheet.cell_value(fila, 10),
                    'proveedor_tipo_documento': sheet.cell_value(fila, 11),
                    'proveedor_numero_documento': sheet.cell_value(fila, 12),
                    'proveedor_nombre': sheet.cell_value(fila, 13),
                    'base_imponible': self._parse_float(sheet.cell_value(fila, 14)),
                    'igv_gravadas': self._parse_float(sheet.cell_value(fila, 15)),
                    'valor_adquisiciones': self._parse_float(sheet.cell_value(fila, 16)),
                    'otros_tributos': self._parse_float(sheet.cell_value(fila, 17)),
                    'importe_total': self._parse_float(sheet.cell_value(fila, 18)),
                    'valor_extranjera': self._parse_float(sheet.cell_value(fila, 19)),
                    'tipo_cambio': self._parse_float(sheet.cell_value(fila, 20)),
                    'fecha_referencia': self._parse_date(sheet.cell_value(fila, 21), datemode),
                    'tipo_referencia': sheet.cell_value(fila, 22),
                    'serie_referencia': sheet.cell_value(fila, 23),
                    'numero_referencia': sheet.cell_value(fila, 24),
                })
            except Exception as e:
                raise UserError(_('Error en la fila %d: %s') % (fila + 1, str(e)))

        # Crear registros en el modelo
        if registros:
            self.env['kmc.compra.historica'].create(registros)
        else:
            raise UserError(_('No se encontraron datos válidos para importar.'))

    def _parse_date(self, value, datemode):
        """Convierte un valor de celda a una fecha de Python."""
        try:
            if isinstance(value, float):  # Fechas en formato Excel
                return xlrd.xldate_as_datetime(value, datemode).date()
            elif isinstance(value, str):  # Fechas en formato texto
                return datetime.strptime(value.strip(), '%Y-%m-%d').date()
        except Exception as e:
           raise UserError(_(f'Error hay fechas vacias en el excel, verifique por favor: %s') % (str(e)))

    def _parse_float(self, value):
        """Convierte un valor a un flotante, o devuelve 0.0 si es inválido."""
        try:
            return float(value) if value else 0.0
        except ValueError:
            return 0.0
