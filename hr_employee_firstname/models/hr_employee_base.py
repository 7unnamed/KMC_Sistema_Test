from odoo import fields, models


class HrEmployeeBase(models.AbstractModel):
    _inherit = "hr.employee.base"

    firstname = fields.Char(string="Nombres")
    lastname = fields.Char(string="Apellidos")
