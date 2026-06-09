# -*- coding: utf-8 -*-

import base64
import xlrd
import dateutil.parser

from datetime import datetime,time
from dateutil.relativedelta import relativedelta

from odoo import fields, models
from odoo.exceptions import UserError


class WizardHHEE(models.TransientModel):
    _name = 'wizard.hhee'

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')

    def descargar_plantilla(self):
        url = 'hr_payroll_community/static/plantillas/Plantilla_hhee.xlsx'
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': url,
        }

    def cargar_hora_extra(self):
        if not self.archivo:
            raise UserError('Debe subir un archivo Excel.')
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel')
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)

        data = []
        for fila in range(1, worksheet.nrows):
            # Empleado
            empleado = worksheet.cell(fila, 0).value
            if not empleado:
                raise UserError('El campo "Empleado" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            employee_id = self.env['hr.employee'].search([
                ('name', '=ilike', empleado)
            ])
            if not employee_id:
                raise UserError('No se encontró un empleado con el nombre {0}, el error proviene de la línea '
                                'número {1} del excel.'.format(empleado, fila + 1))

            # Fecha inicio
            fecha_inicio = worksheet.cell(fila, 1).value
            if not fecha_inicio:
                raise UserError('El campo "Fecha desde" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if type(fecha_inicio) == str:
                fecha_inicio = dateutil.parser.parse(fecha_inicio, dayfirst=True)
            else:
                fecha_inicio = xlrd.xldate_as_datetime(fecha_inicio, wb.datemode)
            fecha_inicio = fecha_inicio + relativedelta(hours=5)

            # Fecha fin
            fecha_fin = worksheet.cell(fila, 2).value
            if not fecha_fin:
                raise UserError('El campo "Fecha hasta" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if type(fecha_fin) == str:
                fecha_fin = dateutil.parser.parse(fecha_fin, dayfirst=True)
            else:
                fecha_fin = xlrd.xldate_as_datetime(fecha_fin, wb.datemode)
            fecha_fin = fecha_fin + relativedelta(hours=5)

            bonificacion = worksheet.cell(fila, 3).value
            he100 = worksheet.cell(fila, 4).value

            data.append({
                'employee_id': employee_id.id,
                'duration_type': 'hours',
                'type': 'cash',
                'date_from': fecha_inicio,
                'date_to': fecha_fin,
                'horas_extras_bonifacion': bonificacion,
                'horas_al_100': he100,
            })

        self.env['hr.overtime'].create(data)