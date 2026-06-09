# -*- coding:utf-8 -*-

import calendar
import math

from dateutil.relativedelta import relativedelta

from odoo import models, fields, api

MESES = {
    1: 'Enero',
    2: 'Febrero',
    3: 'Marzo',
    4: 'Abril',
    5: 'Mayo',
    6: 'Junio',
    7: 'Julio',
    8: 'Agosto',
    9: 'Setiembre',
    10: 'Octubre',
    11: 'Noviembre',
    12: 'Diciembre',
}


class Payslip(models.Model):
    _inherit = 'hr.payslip'

    def _compute_partner_id(self):
        for record in self:
            partner_id = self.env['res.partner'].search([
                ('vat', '=', record.employee_id.identification_id)
            ], limit=1)
            if not partner_id:
                partner_id = self.env['res.partner'].create({
                    'name': record.employee_id.name,
                    'vat': record.employee_id.identification_id,
                    'l10n_latam_identification_type_id': record.employee_id.identification_type_id.id,
                })
            partner_id.write({'email': record.employee_id.work_email})
            record.partner_id = partner_id
            record.actualizar_partner_id = True

    @api.depends('employee_id', 'date_to')
    def _compute_mail_data(self):
        for record in self:
            mail_empleado = ''
            mail_fecha = ''
            if record.employee_id:
                if record.employee_id.nombres:
                    mail_empleado = '{0} {1}'.format(mail_empleado, record.employee_id.nombres)
                if record.employee_id.primer_apellido:
                    mail_empleado = '{0} {1}'.format(mail_empleado, record.employee_id.primer_apellido)
                if record.employee_id.segundo_apellido:
                    mail_empleado = '{0} {1}'.format(mail_empleado, record.employee_id.segundo_apellido)
                if mail_empleado:
                    mail_empleado = ' '.join(mail_empleado.split()).title()
                else:
                    mail_empleado = record.employee_id.name.title()
            if record.date_to:
                mail_fecha = '{0} {1}'.format(MESES[record.date_to.month], record.date_to.year)
            record.mail_empleado = mail_empleado
            record.mail_fecha = mail_fecha

    attendance_days = fields.Float(compute='_compute_attendance', string = 'Días Trab.', store=True)
    attendance_hours = fields.Float(compute='_compute_attendance', string = 'Horas Trab.', store=True)
    actualizar_partner_id = fields.Boolean(
        compute='_compute_partner_id',
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Contacto',
    )
    mail_empleado = fields.Char(
        string='Nombre empleado para email',
        compute='_compute_mail_data',
    )
    mail_fecha = fields.Char(
        string='Fecha boleta para email',
        compute='_compute_mail_data',
    )
    fecha_pago = fields.Date(string='Fecha de Pago')

    @api.depends('employee_id', 'date_from', 'date_to')
    def _compute_attendance(self):
        for payslip in self:
            attendance = self.env['hr.attendance'].search([
                ('employee_id', '=', payslip.employee_id.id),
                ('check_in', '>=', payslip.date_from),
                ('check_out', '<=', payslip.date_to)
            ])
            total_days = sum(attendance.mapped('worked_days'))
            total_hours = sum(attendance.mapped('worked_hours'))
            payslip.attendance_days = total_days
            payslip.attendance_hours = total_hours

    def get_mes(self):
        return '{0} - {1}'.format(self.date_to.strftime('%m'), self.date_to.strftime('%Y'))

    def get_fecha_pago(self):
        if self.planilla_cese:
            fecha_pago = '{0}'.format(self.date_to.strftime('%d.%m.%Y'))
        elif self.payslip_run_id.fecha_pago:
            # fecha_pago = self.payslip_run_id.fecha_pago
            fecha_pago = '{0}'.format(self.payslip_run_id.fecha_pago.strftime('%d.%m.%Y'))
        else:
            inicio_mes = self.date_to.replace(day=1)
            fin_mes = inicio_mes + relativedelta(months=1, days=-1)
            fecha_pago = '{0}'.format(fin_mes.strftime('%d.%m.%Y'))
        return fecha_pago

    def get_prestamos(self):
        prestamos = []
        loan_ids = self.env['hr.loan'].search([
            ('employee_id', '=', self.employee_id.id),
            ('state', '=', 'approve'),
            ('balance_amount', '>', 0),
        ])
        for loan_id in loan_ids:

            prestamos.append({
                'name': loan_id.name,
                'importe': loan_id.total_amount,
                'pagado': loan_id.total_paid_amount,
                'balance': loan_id.balance_amount,
            })
        return prestamos

    def get_periodo_vacacional(self):
        vacaciones = []
        paid_leave_ids = self.env['hr.leave']
        processed_ids = set()

        if not self.date_to:
            raise ValueError("La fecha final (date_to) no está configurada.")

        mes_inicio = self.date_to.replace(day=1)
        mes_fin = self.date_to.replace(day=calendar.monthrange(self.date_to.year, self.date_to.month)[1])

        print(f"DEBUG: Fecha hasta (self.date_to): {self.date_to}")
        print(f"DEBUG: Mes calendario actual basado en date_to: {mes_inicio} - {mes_fin}")

        all_leaves = self.env['hr.leave'].search([('employee_id', '=', self.employee_id.id)])
        print(
            f"DEBUG: Todas las vacaciones del empleado: {[(l.id, l.request_date_from, l.request_date_to) for l in all_leaves]}")

        leave_ids = self.env['hr.leave'].search([
            ('employee_id', '=', self.employee_id.id),
            ('request_date_from', '>=', mes_inicio),
            ('request_date_to', '<=', mes_fin),
            ('holiday_status_id.vacaciones', '=', True),
        ])
        leave_ids = leave_ids.filtered(lambda x: x.id not in processed_ids)
        processed_ids.update(leave_ids.ids)
        paid_leave_ids |= leave_ids
        print(f"Caso 1: Vacaciones completamente dentro del mes calendario actual. IDs procesados: {leave_ids.ids}")

        leave_ids = self.env['hr.leave'].search([
            ('employee_id', '=', self.employee_id.id),
            ('request_date_from', '<', mes_inicio),
            ('request_date_to', '>=', mes_inicio),
            ('request_date_to', '<=', mes_fin),
            ('holiday_status_id.vacaciones', '=', True),
        ])
        leave_ids = leave_ids.filtered(lambda x: x.id not in processed_ids)
        processed_ids.update(leave_ids.ids)
        paid_leave_ids |= leave_ids
        print(
            f"Caso 2: Vacaciones que comienzan antes y terminan dentro del mes calendario actual. IDs procesados: {leave_ids.ids}")

        leave_ids = self.env['hr.leave'].search([
            ('employee_id', '=', self.employee_id.id),
            ('request_date_from', '>=', mes_inicio),
            ('request_date_from', '<=', mes_fin),
            ('request_date_to', '>', mes_fin),
            ('holiday_status_id.vacaciones', '=', True),
        ])
        leave_ids = leave_ids.filtered(lambda x: x.id not in processed_ids)
        processed_ids.update(leave_ids.ids)
        paid_leave_ids |= leave_ids
        print(
            f"Caso 3: Vacaciones que comienzan dentro y terminan después del mes calendario actual. IDs procesados: {leave_ids.ids}")

        for vacation_id in paid_leave_ids:
            ano_inicio = int(vacation_id.periodo_vacacional_id.name.split(':')[0].split(' ')[1])
            vacaciones.append({
                'name': '{0} - {1}'.format(ano_inicio, ano_inicio + 1),
                'inicio': vacation_id.request_date_from.strftime("%d-%m-%Y"),
                'fin': vacation_id.request_date_to.strftime("%d-%m-%Y"),
            })

        print(f"Vacaciones finales procesadas: {vacaciones}")
        return vacaciones

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)

    def get_sueldo_basico(self):
        sueldo_nominal = self.contract_id.wage  # O cualquier método que defina el sueldo
        dias_trabajados = self.get_dias_trabajados()

        # Redondeo explícito en el cálculo
        sueldo_basico = (sueldo_nominal / 30) * dias_trabajados
        print(sueldo_basico)
        return sueldo_basico

    #def get_dias_trabajados(self):
        # dias_vac = sum(self.worked_days_line_ids.filtered(
        #     lambda o: o.code == 'VAC'
        # ).mapped('number_of_days'))
        # return self.dias_trabajados - dias_vac
        #return self.dias_trabajados
    def get_dias_trabajados(self):
        dias_id = self.line_ids.filtered(lambda x: x.salary_rule_id.code == 'JORDIAS')
        if dias_id:
            return dias_id.total
        return 0.00

    def get_hr_jor(self):
        jorhrs_id = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_JORHRSB'))
        if jorhrs_id:
            return jorhrs_id.total
        return 0.00

    def get_min_jor(self):
        jormin_id = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_JORMIN'))
        if jormin_id:
            return jormin_id.total
        return 0.00

    def get_horas_feriado_trabajado_regla(self):
        self.ensure_one()
        feriado_line = self.input_line_ids.filtered(lambda x: x.code == 'DFTD')
        return feriado_line.amount if feriado_line else 0.0

    def get_hre_jor(self):
        jorhrse_id = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_JORHRSE'))
        if jorhrse_id:
            return jorhrse_id.total
        return 0.00

    def get_mine_jor(self):
        jormine_id = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_JORMINE'))
        if jormine_id:
            return jormine_id.total
        return 0.00

    def get_dias_vacaciones(self):
        vacd_id = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_VACD'))
        if vacd_id:
            return vacd_id.total
        return 0.00


    def get_dias_lic_fall(self):
        lic_fall_id = self.line_ids.filtered(lambda x: x.salary_rule_id.code == 'LICFALLD')
        if lic_fall_id:
            return lic_fall_id.total
        return 0.00

    def get_dias_sdmed(self):
        subsidio_id = self.line_ids.filtered(lambda x: x.salary_rule_id.code == 'SDMED')
        if subsidio_id:
            return subsidio_id.total
        return 0.00

    def get_dias_maternidad(self):
        subsmaterd_id = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_SUBSMATERD'))
        if subsmaterd_id:
            return subsmaterd_id.total
        return 0.00

    def get_dias_descanso_medico(self):
        dmed_id = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_DMED'))
        if dmed_id:
            return dmed_id.total
        return 0.00

    def get_dias_licencia_con_goce(self):
        licgoced_id = self.line_ids.filtered(lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_salary_rule_LICGOCED'))
        if licgoced_id:
            return licgoced_id.total
        return 0.00

    def enviar_correo_boleta(self):
        self.ensure_one()
        self.partner_id.write({'email': self.employee_id.work_email})
        template_id = self.env['ir.model.data'].xmlid_to_res_id('reporte_boleta.boleta_pago_mail_template', raise_if_not_found=False)
        ctx = {
            'default_model': 'hr.payslip',
            'default_res_id': self.ids[0],
            'default_use_template': bool(template_id),
            'default_template_id': template_id,
            'default_composition_mode': 'comment',
            'force_email': True,
        }
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(False, 'form')],
            'view_id': False,
            'target': 'new',
            'context': ctx,
        }
