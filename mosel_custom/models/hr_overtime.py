# -*- coding: utf-8 -*-

import pytz

from dateutil import relativedelta
from datetime import time

from odoo import fields, models, api
from odoo.exceptions import ValidationError


class HrOvertTime(models.Model):
    _inherit = 'hr.overtime'

    def get_horas_extras(self, sexagesimal_extra, hours):
        _hrs_25 = 0
        _hrs_35 = 0
        if 0 < sexagesimal_extra <= 2.59:
            _hrs_25 = hours
        elif sexagesimal_extra > 2.59:
            _hrs_25 = 2
            _hrs_35 = hours - 2
        return _hrs_25, _hrs_35

    @api.depends('date_from', 'date_to')
    @api.onchange('horas_extras_bonifacion', 'horas_al_100')
    def _get_days(self):
        for recd in self:
            if recd.date_from and recd.date_to:
                if recd.date_from > recd.date_to:
                    raise ValidationError('La fecha de inicio debe ser anterior a la fecha de finalización')
        for sheet in self:
            if sheet.date_from and sheet.date_to:
                start_dt = fields.Datetime.from_string(sheet.date_from)
                finish_dt = fields.Datetime.from_string(sheet.date_to)
                s = finish_dt - start_dt
                difference = relativedelta.relativedelta(finish_dt, start_dt)
                hours = difference.hours
                minutes = difference.minutes
                days_in_mins = s.days * 24 * 60
                hours_in_mins = hours * 60
                days_no = ((days_in_mins + hours_in_mins + minutes) / (24 * 60))
                sexagesimal_extra = difference.hours + difference.minutes / 100
                centesimal_extra = difference.hours + difference.minutes / 60
                if self.env['ir.config_parameter'].sudo().get_param('calculo_horas_extra') == 'sexagesimal':
                    hours = sexagesimal_extra
                else:
                    hours = centesimal_extra

                # Traer HEX
                _hrs_25 = 0.00
                _hrs_35 = 0.00
                _hrs_100 = 0.00
                _tasa_diaria = sheet.tasa_hora
                _tasa_25 = 0.00
                _tasa_35 = 0.00
                _tasa_100 = 0.00
                if sheet.horas_al_100:
                    _hrs_100 = hours
                    _tasa_25 = 0.00
                    _tasa_35 = 0.00
                    _tasa_100 = (_tasa_diaria * _hrs_100) * 2

                else:
                    _hrs_25, _hrs_35 = self.get_horas_extras(sexagesimal_extra, hours)
                    _tasa_25 = self.my_round(self.my_round((_tasa_diaria * 1.25), 2) * _hrs_25, 2)
                    _tasa_35 = self.my_round(self.my_round((_tasa_diaria * 1.35), 2) * _hrs_35, 2)

                _importe_he = (_tasa_25 + _tasa_35 + _tasa_100)
                bonifacion_extra_1 = 0
                bonifacion_extra_2 = 0
                bonifacion_extra_3 = 0

                if sheet.horas_extras_bonifacion:
                    hasta = pytz.utc.localize(sheet.date_to).astimezone(pytz.timezone(self.env.user.tz))
                    hasta_hora = hasta.replace(second=0).time()

                    grupo1_inicio = time(0, 0)
                    grupo1_fin = time(2, 0)

                    grupo2_inicio = time(2, 1)
                    grupo2_fin = time(4, 0)

                    grupo3_inicio = time(4, 1)
                    grupo3_fin = time(7, 0)

                    if grupo1_inicio <= hasta_hora <= grupo1_fin:
                        if _importe_he < 45:
                            bonifacion_extra_1 = 45 - _importe_he
                    elif grupo2_inicio <= hasta_hora <= grupo2_fin:
                        if _importe_he < 65:
                            bonifacion_extra_2 = 65 - _importe_he
                    elif grupo3_inicio <= hasta_hora <= grupo3_fin:
                        if _importe_he < 85:
                            bonifacion_extra_3 = 85 - _importe_he

                sheet.update({
                    'centesimal_extra': centesimal_extra,
                    'sexagesimal_extra': sexagesimal_extra,
                    'hrs_25': _hrs_25 if sheet.duration_type == 'hours' else days_no,
                    'hrs_35': _hrs_35 if sheet.duration_type == 'hours' else days_no,
                    'hrs_100': _hrs_100 if sheet.duration_type == 'hours' else days_no,
                    'tasa_25': _tasa_25 if sheet.duration_type == 'hours' else days_no,
                    'tasa_35': _tasa_35 if sheet.duration_type == 'hours' else days_no,
                    'tasa_100': _tasa_100 if sheet.horas_al_100 else 0,
                    'bonifacion_extra_1': bonifacion_extra_1,
                    'bonifacion_extra_2': bonifacion_extra_2,
                    'bonifacion_extra_3': bonifacion_extra_3,
                    'importe_he': _importe_he if sheet.duration_type == 'hours' else days_no,
                    'importe_bonifaciones': bonifacion_extra_1 + bonifacion_extra_2 + bonifacion_extra_3,
                })