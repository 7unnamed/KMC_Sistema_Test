# -*- coding: utf-8 -*-

import base64
import xlrd

from datetime import datetime, time
from dateutil.relativedelta import relativedelta

from odoo import fields, models
from odoo.exceptions import UserError


class ImportarAsistencia(models.TransientModel):
    _name = "importar.asistencia"

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')

    def cargar_producto(self):
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel')
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)

        errores = []

        for fila in range(7, worksheet.nrows):
            dni = worksheet.cell(fila, 1).value
            if type(dni) == float:
                dni = str(int(dni))
            if not dni:
                errores.append({
                    'tipo': 'error',
                    'name': 'El campo "RUT" es obligatorio en la línea número {0} del excel.'.format(fila + 1),
                    'importar_asistencia_id': self.id,
                })
                continue
            employee_id = self.env['hr.employee'].search([
                ('identification_id', '=', dni)
            ])
            if not employee_id:
                errores.append({
                    'tipo': 'error',
                    'name': 'No se encontró un empleado con el Nº identificación: {0}, este error proviene de la línea número {1} del excel.'.format(dni, fila + 1),
                    'importar_asistencia_id': self.id,
                })
                continue
            fecha = worksheet.cell(fila, 6).value
            if not fecha:
                errores.append({
                    'tipo': 'error',
                    'name': 'El campo "Fecha" es obligatorio en la línea número {0} del excel.'.format(fila + 1),
                    'importar_asistencia_id': self.id,
                })
                continue
            fecha = datetime(*xlrd.xldate_as_tuple(fecha, wb.datemode))
            hora_entrada = worksheet.cell(fila, 12).value
            hora_salida = worksheet.cell(fila, 13).value
            if hora_entrada and hora_salida:
                entrada = time(*xlrd.xldate_as_tuple(hora_entrada, wb.datemode)[3:])
                salida = time(*xlrd.xldate_as_tuple(hora_salida, wb.datemode)[3:])

                attendance_ids = self.env['hr.attendance'].search([
                    ('employee_id', '=', employee_id.id),
                    ('check_in', '>=', fecha.strftime('%Y-%m-%d 00:00:00')),
                    ('check_in', '<=', fecha.strftime('%Y-%m-%d 23:59:59')),
                ])
                if attendance_ids:
                    errores.append({
                        'tipo': 'warning',
                        'name': 'El empleado con Nº identificación: {0}, ya cuenta con un registro de asistencia '
                                'para el dia: {1}, por lo cual se ha ignorado el registro que figura '
                                'en la línea número {2} del excel.'.format(dni, fecha.strftime('%d/%m/%Y'), fila + 1),
                        'importar_asistencia_id': self.id,
                    })
                    continue
                else:
                    self.env['hr.attendance'].create({
                        'employee_id': employee_id.id,
                        'check_in': datetime.combine(fecha, entrada) + relativedelta(hours=5),
                        'check_out': datetime.combine(fecha, salida) + relativedelta(hours=5),
                    })
            else:
                errores.append({
                    'tipo': 'warning',
                    'name': 'El empleado con Nº identificación: {0}, no cuenta con hora de entrada y/o salida '
                            'para el dia: {1}, por lo cual se ha ignorado el registro que figura '
                            'en la línea número {2} del excel.'.format(dni, fecha.strftime('%d/%m/%Y'), fila + 1),
                    'importar_asistencia_id': self.id,
                })

        if errores:
            resumen_ids = self.env['resumen.importar.asistencia'].create(errores)
            return {
                'name': 'Resumen importación asistencia',
                'view_mode': 'tree',
                'res_model': 'resumen.importar.asistencia',
                'type': 'ir.actions.act_window',
                'domain': [('id', 'in', resumen_ids.ids)],
                'target': 'main',
            }
        else:
            return {
                'effect': {
                    'type': 'rainbow_man',
                    'message': 'La carga se subió exitosamente sin ningún error ni advertencia.',
                }
            }