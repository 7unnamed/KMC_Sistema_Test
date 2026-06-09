# -*- coding: utf-8 -*-

import base64
import xlrd
import dateutil.parser

from datetime import datetime,time
from dateutil.relativedelta import relativedelta

from odoo import fields, models
from odoo.exceptions import UserError


class WizardOtraEntrada(models.TransientModel):
    _name = 'wizard.otra.entrada'

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')

    def cargar_otra_entrada(self):
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel')
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)

        data = []
        for fila in range(1, worksheet.nrows):
            empleado = worksheet.cell(fila, 0).value
            if not empleado:
                raise UserError('El campo "Empleado" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            empleado = " ".join(empleado.split())
            employee_id = self.env['hr.employee'].search([
                ('name', '=ilike', empleado)
            ])
            if not employee_id:
                raise UserError('No se encontró un empleado con el nombre {0}, el error proviene de la línea '
                                'número {1} del excel.'.format(empleado, fila + 1))

            name = worksheet.cell(fila, 1).value
            if not name:
                raise UserError('El campo "Concepto" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            name = " ".join(name.split())

            code = worksheet.cell(fila, 2).value
            if not code:
                raise UserError('El campo "REGLA SALARIAL" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            code = " ".join(code.split())

            fecha_inicio = worksheet.cell(fila, 3).value
            if not fecha_inicio:
                raise UserError('El campo "Fecha de inicio nomina" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if type(fecha_inicio) == str:
                fecha_inicio = dateutil.parser.parse(fecha_inicio, dayfirst=True).date()
            else:
                fecha_inicio = xlrd.xldate_as_datetime(fecha_inicio, wb.datemode).date()

            fecha_fin = worksheet.cell(fila, 4).value
            if not fecha_fin:
                raise UserError('El campo "Fecha de finalización de nomina" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if type(fecha_fin) == str:
                fecha_fin = dateutil.parser.parse(fecha_fin, dayfirst=True).date()
            else:
                fecha_fin = xlrd.xldate_as_datetime(fecha_fin, wb.datemode).date()

            amount = worksheet.cell(fila, 5).value
            if not amount:
                raise UserError('El campo "Monto" es obligatorio en la línea número {0} del excel.'.format(fila + 1))

            data.append({
                'employee_id': employee_id.id,
                'name': name,
                'code': code,
                'fch_inicio': fecha_inicio,
                'fch_fin': fecha_fin,
                'amount': amount,
            })

        self.env['otra.entrada'].create(data)
