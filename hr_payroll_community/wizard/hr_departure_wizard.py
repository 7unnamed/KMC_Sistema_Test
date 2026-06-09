# -*- coding: utf-8 -*-

import math

from odoo import api, fields, models,_
from odoo.exceptions import UserError


class HrDepartureWizard(models.TransientModel):
    _inherit = 'hr.departure.wizard'

    def _get_or_create_cese_run(self, employee, date_start, date_end):
        """Retorna un hr.payslip.run válido para asignar payslip_run_id.
        Prioridad:
        1) active_id si el wizard viene desde hr.payslip.run
        2) buscar una planilla del rango para la compañía
        3) crear una nueva planilla de cese
        """
        ctx = self.env.context
        active_model = ctx.get('active_model')
        active_id = ctx.get('active_id')

        HrPayslipRun = self.env['hr.payslip.run'].with_company(employee.company_id)

        # 1) Si viene desde una planilla, usarla
        if active_model == 'hr.payslip.run' and active_id:
            run = HrPayslipRun.browse(active_id).exists()
            if run:
                # Seguridad multi-compañía: que coincida compañía
                if run.company_id and run.company_id != employee.company_id:
                    raise UserError(_("La planilla activa pertenece a otra compañía."))
                return run

        # 2) Buscar una planilla existente que cubra el rango
        # Ajusta estados según tu localización si fuese necesario
        run = HrPayslipRun.search([
            # ('company_id', '=', employee.company_id.id),
            ('date_start', '<=', date_start),
            ('date_end', '>=', date_end),
            ('state', 'in', ['draft', 'verify']),
        ], order='date_start desc, id desc', limit=1)

        if run:
            return run

        month_label = fields.Date.to_date(date_start).strftime("%m/%Y")
        run_name = _("PLANILLA CESE %s (%s)") % (employee.name or '', month_label)

        new_run = HrPayslipRun.create({
            'name': run_name,
            'date_start': date_start,
            'date_end': date_end,
            # 'company_id': employee.company_id.id,
        })
        return new_run

    # def action_register_departure(self):
    #     res = super(HrDepartureWizard, self).action_register_departure()
    #     employee = self.employee_id
    #     from_date = self.departure_date.replace(day=1)
    #     to_date = self.departure_date
    #
    #     # porcentaje afp
    #     porcentaje_afp = 0.13
    #     if employee.sistema_pension == 'afp':
    #         afp_mixta = employee.mixta
    #         comision_afp_id = self.env['comision.prima.afp'].search([
    #             ('ano.name', '=', to_date.year),
    #             ('mes', '=', '{0:02d}'.format(to_date.month)),
    #         ])
    #         if not comision_afp_id:
    #             raise UserError('No se encontró la configuración para las AFP.')
    #         if len(comision_afp_id) > 1:
    #             raise UserError('Se encontró más de una configuración para las AFP.')
    #
    #         afp_id = comision_afp_id.line_ids.filtered(lambda x: x.afp_id == employee.afp_id)
    #         if not afp_id:
    #             raise UserError('No se encontró la AFP del empleado')
    #         if len(afp_id) > 1:
    #             raise UserError('Se encontró más de una AFP del empleado')
    #
    #         porcentaje_afp = afp_id.aporte_obligatorio + afp_id.prima_seguro
    #         if not afp_mixta:
    #             porcentaje_afp += afp_id.comision_flujo
    #         porcentaje_afp = self.my_round(porcentaje_afp / 100, 5)
    #
    #     slip_data = self.with_context(
    #         es_cese=True,
    #         fch_cese=self.departure_date,
    #         porcentaje_afp=porcentaje_afp,
    #     ).env['hr.payslip'].onchange_employee_id(
    #         from_date,
    #         to_date,
    #         employee.id,
    #         contract_id=False,
    #     )
    #     data = {
    #         'employee_id': employee.id,
    #         'name': slip_data['value'].get('name'),
    #         'struct_id': slip_data['value'].get('struct_id'),
    #         'contract_id': slip_data['value'].get('contract_id'),
    #         'payslip_run_id': active_id,
    #         'input_line_ids': [(0, 0, x) for x in slip_data['value'].get('input_line_ids')],
    #         'worked_days_line_ids': [(0, 0, x) for x in slip_data['value'].get('worked_days_line_ids')],
    #         'date_from': from_date,
    #         'date_to': to_date,
    #         # 'credit_note': run_data.get('credit_note'),
    #         'company_id': employee.company_id.id,
    #         'planilla_cese': True,
    #     }
    #     payslip_id = self.env['hr.payslip'].create(data)
    #     payslip_id.compute_sheet()
    #     return res

    def action_register_departure(self):
        res = super(HrDepartureWizard, self).action_register_departure()

        employee = self.employee_id
        from_date = self.departure_date.replace(day=1)
        to_date = self.departure_date

        # porcentaje afp
        porcentaje_afp = 0.13
        if employee.sistema_pension == 'afp':
            afp_mixta = employee.mixta
            comision_afp_id = self.env['comision.prima.afp'].search([
                ('ano.name', '=', to_date.year),
                ('mes', '=', '{0:02d}'.format(to_date.month)),
            ])
            if not comision_afp_id:
                raise UserError(_('No se encontró la configuración para las AFP.'))
            if len(comision_afp_id) > 1:
                raise UserError(_('Se encontró más de una configuración para las AFP.'))

            afp_id = comision_afp_id.line_ids.filtered(lambda x: x.afp_id == employee.afp_id)
            if not afp_id:
                raise UserError(_('No se encontró la AFP del empleado'))
            if len(afp_id) > 1:
                raise UserError(_('Se encontró más de una AFP del empleado'))

            porcentaje_afp = afp_id.aporte_obligatorio + afp_id.prima_seguro
            if not afp_mixta:
                porcentaje_afp += afp_id.comision_flujo
            porcentaje_afp = self.my_round(porcentaje_afp / 100, 5)

        # Obtener/crear la planilla (batch) para asignar payslip_run_id
        payslip_run = self._get_or_create_cese_run(employee, from_date, to_date)

        slip_data = self.with_context(
            es_cese=True,
            fch_cese=self.departure_date,
            porcentaje_afp=porcentaje_afp,
        ).env['hr.payslip'].onchange_employee_id(
            from_date,
            to_date,
            employee.id,
            contract_id=False,
        )

        data = {
            'employee_id': employee.id,
            'name': slip_data['value'].get('name'),
            'struct_id': slip_data['value'].get('struct_id'),
            'contract_id': slip_data['value'].get('contract_id'),
            'payslip_run_id': payslip_run.id,
            'input_line_ids': [(0, 0, x) for x in slip_data['value'].get('input_line_ids', [])],
            'worked_days_line_ids': [(0, 0, x) for x in slip_data['value'].get('worked_days_line_ids', [])],
            'date_from': from_date,
            'date_to': to_date,
            'company_id': employee.company_id.id,
            'planilla_cese': True,
        }

        payslip = self.env['hr.payslip'].with_company(employee.company_id).create(data)
        payslip.compute_sheet()

        return res

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)