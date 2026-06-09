# Copyright 2019 Creu Blanca
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import RedirectWarning, UserError



class HrEmployee(models.Model):

    _inherit = "hr.employee"

    padre_madre = fields.Boolean(string="Padre/Madre", default=False)
    apto = fields.Char(string="Apto/No apto")
    ini_date_medical = fields.Date(string="E.Med.Fecha Hecho")
    end_date_medical = fields.Date(string="E.Med.Fecha Venc.")
    ini_date_contract = fields.Date(string="Inicio de Contrato")
    end_date_contract = fields.Date(string="Fin de Contrato")

    medical_examination_ids = fields.One2many(
        comodel_name="hr.employee.medical.examination",
        inverse_name="employee_id",
    )

    medical_examination_count = fields.Integer(
        compute="_compute_medical_examination_count",
    )

    can_see_examinations_button = fields.Boolean(
        compute="_compute_can_see_examinations_button",
    )

    @api.depends("medical_examination_ids")
    def _compute_medical_examination_count(self):
        for record in self:
            record.medical_examination_count = len(record.medical_examination_ids)
            record._compute_contract()
            record._hijos()
            _estado =""
            if record.medical_examination_count > 0:
                record.ini_date_medical = record.medical_examination_ids[-1].date
                record.end_date_medical = record.medical_examination_ids[-1].end_date
                if record.medical_examination_ids[-1].result == "passed" :
                    _estado = "APTO"
                elif record.medical_examination_ids[-1].result =="passed_restrictions":
                    _estado = "APTO CON RESTRICCIONES" 
                elif record.medical_examination_ids[-1].result == "failed":
                    _estado = "NO APTO"
                record.apto = _estado


                
    def _compute_contract(self):
        try:
            contratos = self.env['hr.contract']
            for empleado in self:
                contratos = contratos.search([['employee_id','=', empleado.id],['state','=', 'open']])
                empleado.ini_date_contract = contratos.date_start
                empleado.end_date_contract = contratos.date_end              
                     
        except Exception as e:
           raise UserError(e)  


    def _hijos(self):
        try:
           for empleado in self:
            if empleado.children > 0:
                empleado.padre_madre = True
        except Exception as e:
           raise UserError(e)  

    def _compute_can_see_examinations_button(self):
        for record in self:
            record.can_see_examinations_button = (
                self.env.uid == record.user_id.id
                or self.env.user.has_group("hr.group_hr_manager")
            )
