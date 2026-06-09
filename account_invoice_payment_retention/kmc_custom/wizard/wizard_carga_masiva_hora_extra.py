# -*- coding: utf-8 -*-

import base64
import xlrd
import dateutil.parser
import math

from datetime import datetime,time
from dateutil.relativedelta import relativedelta

from odoo import fields, models
from odoo.exceptions import UserError


class WizardCargaMasivaHoraExtra(models.TransientModel):
    _name = 'wizard.carga.masiva.hora.extra'

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')

    def descargar_plantilla(self):
        url = 'kmc_custom/static/plantillas/Plantilla_hhee_kmc.xlsx'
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
        for fila in range(7, worksheet.nrows):
            ficha = worksheet.cell(fila, 0).value
            ing_25 = worksheet.cell(fila, 15).value
            sal_25 = worksheet.cell(fila, 16).value
            sal_35 = worksheet.cell(fila, 17).value
            dt_100 = worksheet.cell(fila, 19).value
            ft_100 = worksheet.cell(fila, 20).value

            if ficha and (ing_25 or sal_25 or sal_35 or dt_100 or ft_100):
                fecha = worksheet.cell(fila, 4).value
                if not fecha:
                    raise UserError('El campo "Fecha" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
                if type(fecha) == str:
                    fecha = dateutil.parser.parse(fecha).date()
                else:
                    fecha = xlrd.xldate_as_datetime(fecha, wb.datemode).date()

                dni = worksheet.cell(fila, 12).value
                if type(dni) == float:
                    dni = str(int(dni))
                if not dni:
                    raise UserError('El campo "DNI" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
                employee_id = self.env['hr.employee'].search([
                    ('identification_id', '=', dni)
                ])
                if not employee_id:
                    raise UserError(
                        'No se encontró un empleado con el Nº identificación: {0}, este error proviene de la línea '
                        'número {1} del excel.'.format(dni, fila + 1)
                    )

                attendance_ids = employee_id.resource_calendar_id.attendance_ids.filtered(lambda x: x.dayofweek == str(fecha.weekday()))
                if attendance_ids:
                    hora_entrada = attendance_ids.sorted(lambda x: x.hour_from)[0].hour_from
                    hora_salida = attendance_ids.sorted(lambda x: x.hour_to)[-1].hour_to
                    horas, minutos = self.float_a_hora(hora_entrada)
                    fecha_entrada = datetime.combine(fecha, time(horas + 5, minutos))
                    horas, minutos = self.float_a_hora(hora_salida)
                    fecha_salida = datetime.combine(fecha, time(horas + 5, minutos))
                else:
                    fecha_entrada = fecha_salida = datetime.combine(fecha, time(13, 0))
                if ing_25:
                    ing_25_en_horas = self.my_round(ing_25 / 60, 2)
                    data.append({
                        'employee_id': employee_id.id,
                        'duration_type': 'hours',
                        'type': 'cash',
                        'date_from': fecha_entrada - relativedelta(minutes=ing_25),
                        # 'date_from': fecha_entrada - relativedelta(hours=ing_25_en_horas),
                        'date_to': fecha_entrada,
                    })
                if sal_25 or sal_35:
                    total = 0
                    if sal_25:
                        total += sal_25
                    if sal_35:
                        total += sal_35
                    total_en_horas = self.my_round(total / 60, 2)
                    data.append({
                        'employee_id': employee_id.id,
                        'duration_type': 'hours',
                        'type': 'cash',
                        'date_from': fecha_salida,
                        'date_to': fecha_salida + relativedelta(minutes=total),
                        # 'date_to': fecha_salida + relativedelta(hours=total_en_horas),
                    })
                if dt_100 or ft_100:
                    total = 0
                    if dt_100:
                        total += dt_100
                    if ft_100:
                        total += ft_100
                    total_en_horas = self.my_round(total / 60, 2)
                    data.append({
                        'employee_id': employee_id.id,
                        'duration_type': 'hours',
                        'type': 'cash',
                        'date_from': fecha_entrada,
                        'date_to': fecha_entrada + relativedelta(minutes=total),
                        # 'date_to': fecha_entrada + relativedelta(hours=total_en_horas),
                        'horas_al_100': True,
                    })

        self.env['hr.overtime'].create(data)

    def float_a_hora(self, num):
        horas = int(num)
        minutos = int((num - horas) * 60)
        return horas, minutos

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)
