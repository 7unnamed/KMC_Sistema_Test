from odoo import models, fields

class CertificadoTrabajoWizard(models.TransientModel):
    _name = 'certificado.trabajo'
    _description = 'Wizard para generar certificado de trabajo'

    employee_ids = fields.Many2one('hr.employee', string='Empleados')
    fecha_emision = fields.Date(string="Fecha de Emisión", default=fields.Date.today)
    company_id = fields.Many2one('res.company',string="Company", default=lambda self: self.env.company)

    def generar_certificado(self):
        return self.env.ref('hr_payroll_community.action_report_employee_certificate').report_action(self)
