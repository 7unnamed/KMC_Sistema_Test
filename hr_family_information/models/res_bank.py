
from odoo import fields, models


class ResBank(models.Model):
    _name = "res.employee.bank"
    _description = 'Datos Bancario Empleado'

    TIPO_MOV = [('CAJA CHICA','CAJA CHICA'),('CTS','CTS'),('SUELDO','SUELDO')]
    TIPO_CTA = [('AHORRO','AHORRO'),('CORRIENTE','CORRIENTE'),('MAESTRA','MAESTRA')]

    bank_id = fields.Many2one('res.bank', 'Banco')
    hr_tipo_cuenta = fields.Selection(string="Cta", selection=TIPO_CTA)
    hr_tipo_mov = fields.Selection(string="Mov", selection=TIPO_MOV)
    currency_id = fields.Many2one('res.currency', string="Moneda" )
    acc_number = fields.Char('N° Cta', required='1')
    acc_cii = fields.Char('CCI')
    employee_id = fields.Many2one('hr.employee', string="Empleado", invisible=1 )