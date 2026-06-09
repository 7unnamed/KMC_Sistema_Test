# -*- coding:utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError


class HrContract(models.Model):
    _inherit = 'hr.contract'

    def get_direccion(self):
        direccion_empleado = ''
        if self.employee_id.tipo:
            tipo = dict(self.employee_id._fields['tipo'].selection).get(self.employee_id.tipo)
            direccion_empleado = tipo
        if self.employee_id.direccion:
            if direccion_empleado:
                direccion_empleado = '{0} {1}'.format(direccion_empleado, self.employee_id.direccion)
            else:
                direccion_empleado = self.employee_id.direccion
        if self.employee_id.tipo_num:
            tipo_num = dict(self.employee_id._fields['tipo_num'].selection).get(self.employee_id.tipo_num)
            if direccion_empleado:
                direccion_empleado = '{0} {1}'.format(direccion_empleado, tipo_num)
            else:
                direccion_empleado = tipo_num
        if self.employee_id.num:
            if direccion_empleado:
                direccion_empleado = '{0} {1}'.format(direccion_empleado, self.employee_id.num)
            else:
                direccion_empleado = self.employee_id.num
        if self.employee_id.distrito_id:
            if direccion_empleado:
                direccion_empleado = '{0} {1}'.format(direccion_empleado, self.employee_id.distrito_id.name)
            else:
                direccion_empleado = self.employee_id.distrito_id.name
        if self.employee_id.provincia_id:
            if direccion_empleado:
                direccion_empleado = '{0} {1}'.format(direccion_empleado, self.employee_id.provincia_id.name)
            else:
                direccion_empleado = self.employee_id.provincia_id.name
        return direccion_empleado
