# -*- coding:utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError

import logging
_logger = logging.getLogger(__name__)



class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    fecha_pago = fields.Date(string='Fecha de Pago')

    def enviar_correo_boleta(self):
        template_id = self.env.ref('reporte_boleta.boleta_pago_mail_template', raise_if_not_found=False)

        if not template_id:
            raise UserError("No se encontró la plantilla de correo para boletas de pago.")

        correos_enviados = 0
        for payslip in self.slip_ids:
            email = payslip.employee_id.work_email or payslip.employee_id.email_personal

            if not email:
                _logger.warning(f"⚠️ No se encontró correo para {payslip.employee_id.name}. Saltando envío.")
                continue  # Saltar empleados sin correo

            mail_id = template_id.with_context(force_email=True).send_mail(payslip.id, force_send=True)

            if mail_id:
                _logger.info(f"✅ Correo enviado a {payslip.employee_id.name} ({email})")

            correos_enviados += 1

        _logger.info(f"📨 Total de correos enviados: {correos_enviados}")
        return True