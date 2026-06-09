# -*- coding: utf-8 -*-

import base64
import xlrd
import dateutil.parser

from datetime import datetime,time
from dateutil.relativedelta import relativedelta

from odoo import fields, models
from odoo.exceptions import UserError


class CargarAusenciaWizard(models.TransientModel):
    _name = 'cargar.ausencia.wizard'

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')

    def descargar_plantilla(self):
        tipo_ausencia = self.env.context.get('tipo_ausencia', False)
        url = '/hr_payroll_community/static/plantillas/'
        if tipo_ausencia == 'vacaciones':
            url = '{0}Plantilla_ausencias_vacaciones.xlsx'.format(url)
        if tipo_ausencia == 'por día':
            url = '{0}Plantilla_ausencias_dias.xlsx'.format(url)
        if tipo_ausencia == 'por hora':
            url = '{0}Plantilla_ausencias_horas.xlsx'.format(url)
        if tipo_ausencia:
            return {
                'type': 'ir.actions.act_url',
                'target': 'new',
                'url': url,
            }

    def cargar_ausencia(self):
        if not self.archivo:
            raise UserError('Debe subir un archivo Excel.')
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel')
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)

        tipo_ausencia = self.env.context.get('tipo_ausencia')
        horas_dic = dict(self.env['hr.leave']._fields['request_hour_from'].selection)
        data = []
        for fila in range(1, worksheet.nrows):
            request_hour_from = False
            request_hour_to = False
            empleado = worksheet.cell(fila, 0).value
            if not empleado:
                raise UserError('El campo "Empleado" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            employee_id = self.env['hr.employee'].search([
                ('name', '=ilike', empleado)
            ])
            if not employee_id:
                raise UserError('No se encontró un empleado con el nombre {0}, el error proviene de la línea '
                                'número {1} del excel.'.format(empleado, fila + 1))

            salida = worksheet.cell(fila, 1).value
            if not salida:
                raise UserError('El campo "Salida Especial" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            leave_type_id = self.env['hr.leave.type'].search([
                ('name', '=ilike', salida)
            ])
            if not leave_type_id:
                raise UserError('No se encontró una salida especial con el nombre {0}, el error proviene de la línea '
                                'número {1} del excel.'.format(salida, fila + 1))

            fecha_inicio = worksheet.cell(fila, 2).value
            if not fecha_inicio:
                raise UserError('El campo "Fecha de inicio" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if tipo_ausencia == 'por hora':
                if type(fecha_inicio) == str:
                    fecha_inicio = dateutil.parser.parse(fecha_inicio, dayfirst=True)
                else:
                    fecha_inicio = xlrd.xldate_as_datetime(fecha_inicio, wb.datemode)
                hora_inicio = fecha_inicio.hour
                minuto_inicio = fecha_inicio.minute
                if hora_inicio >= 12:
                    if hora_inicio >= 13:
                        hora_inicio = hora_inicio - 12
                    hora_texto = '{0}:{1:02d} PM'.format(
                        hora_inicio,
                        minuto_inicio,
                    )
                else:
                    hora_texto = '{0}:{1:02d} AM'.format(
                        hora_inicio,
                        minuto_inicio,
                    )
                for key, value in horas_dic.items():
                    if value == hora_texto:
                        request_hour_from = key
                        break
                fecha_inicio = fecha_inicio.date()
            else:
                if type(fecha_inicio) == str:
                    fecha_inicio = dateutil.parser.parse(fecha_inicio, dayfirst=True).date()
                else:
                    fecha_inicio = xlrd.xldate_as_datetime(fecha_inicio, wb.datemode).date()

            fecha_fin = worksheet.cell(fila, 3).value
            if not fecha_fin:
                raise UserError('El campo "Fecha de finalización" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
            if tipo_ausencia == 'por hora':
                if type(fecha_fin) == str:
                    fecha_fin = dateutil.parser.parse(fecha_fin, dayfirst=True)
                else:
                    fecha_fin = xlrd.xldate_as_datetime(fecha_fin, wb.datemode)
                hora_fin = fecha_fin.hour
                minuto_fin = fecha_fin.minute
                if hora_fin >= 12:
                    if hora_fin >= 13:
                        hora_fin = hora_fin - 12
                    hora_texto = '{0}:{1:02d} PM'.format(
                        hora_fin,
                        minuto_fin,
                    )
                else:
                    hora_texto = '{0}:{1:02d} AM'.format(
                        hora_fin,
                        minuto_fin,
                    )
                for key, value in horas_dic.items():
                    if value == hora_texto:
                        request_hour_to = key
                        break
                fecha_fin = fecha_fin.date()
            else:
                if type(fecha_fin) == str:
                    fecha_fin = dateutil.parser.parse(fecha_fin, dayfirst=True).date()
                else:
                    fecha_fin = xlrd.xldate_as_datetime(fecha_fin, wb.datemode).date()

            if tipo_ausencia == 'vacaciones':
                periodo_vacacional = worksheet.cell(fila, 4).value
                if not periodo_vacacional:
                    raise UserError('El campo "Periodo vacacional" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
                periodo_vacacional_id = self.env['hr.periodo.vacacional'].search([
                    ('name', '=ilike', periodo_vacacional),
                    ('employee_id', '=', employee_id.id),
                ])
                if not periodo_vacacional_id:
                    raise UserError('No se encontró un periodo vacacional con el nombre {0}, el error proviene de la línea '
                                    'número {1} del excel.'.format(salida, fila + 1))

            ausencia = {
                'employee_id': employee_id.id,
                'holiday_status_id': leave_type_id.id,
                'request_date_from': fecha_inicio,
                'request_date_to': fecha_fin,
                'periodo_vacacional_id': periodo_vacacional_id.id if tipo_ausencia == 'vacaciones' else False,
            }

            if tipo_ausencia == 'por hora':
                if not request_hour_from:
                    raise UserError('Error obteniendo hora de inicio')
                if not request_hour_to:
                    raise UserError('Error obteniendo hora de fin')
                ausencia['request_unit_hours'] = True
                ausencia['request_hour_from'] = request_hour_from
                ausencia['request_hour_to'] = request_hour_to

            data.append(ausencia)

        self.env['hr.leave'].with_context(leave_skip_date_check=True).create(data)
