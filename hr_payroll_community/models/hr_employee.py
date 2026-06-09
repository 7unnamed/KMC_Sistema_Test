# -*- coding:utf-8 -*-

import io
import xlsxwriter
import base64

from odoo import api, fields, models
from odoo.exceptions import UserError


class HrEmployee(models.Model):
    _inherit = 'hr.employee'
    _description = 'Employee'

    def _compute_payslip_count(self):
        payslip_data = self.env['hr.payslip'].sudo().read_group([('employee_id', 'in', self.ids)], ['employee_id'], ['employee_id'])
        result = dict((data['employee_id'][0], data['employee_id_count']) for data in payslip_data)
        for employee in self:
            employee.payslip_count = result.get(employee.id, 0)

    def _compute_periodo_vacacional_count(self):
        periodo_vacacional_data = self.env['hr.periodo.vacacional'].sudo().read_group([('employee_id', 'in', self.ids)], ['employee_id'], ['employee_id'])
        result = dict((data['employee_id'][0], data['employee_id_count']) for data in periodo_vacacional_data)
        for employee in self:
            employee.periodo_vacacional_count = result.get(employee.id, 0)

    def _compute_sueldo(self):
        contract_obj = self.env['hr.contract']
        for empleado in self:
            contract_id = contract_obj.search([
                ('employee_id', '=', empleado.id),
                ('state', '=', 'open'),
            ])
            empleado.sueldo = contract_id.wage
            empleado.tipo_contrato = contract_id.type_id

    slip_ids = fields.One2many('hr.payslip', 'employee_id', string='Payslips', readonly=True, help="payslip")
    payslip_count = fields.Integer(compute='_compute_payslip_count', string='Payslip Count')
    periodo_vacacional_count = fields.Integer(
        compute='_compute_periodo_vacacional_count',
        string='Cantidad de periodos vacacionales',
    )
    periodo_vacacional_ids = fields.One2many(
        comodel_name='hr.periodo.vacacional',
        string='Periodos vacacionales',
        inverse_name='employee_id',
    )
    asignacion_familiar = fields.Boolean(string='Asignación Familiar')
    sistema_pension = fields.Selection(selection=[
        ('afp', 'AFP'),
        ('onp', 'ONP'),
    ], string='Sistema de Pensión', groups="hr.group_hr_user")
    # TODO: BORRAR afp_asociado cuando todo se haya migrado a afp_id
    afp_asociado = fields.Selection(selection=[
        ('habitat', 'Habitat AFP'),
        ('integra', 'Integra AFP'),
        ('prima', 'Prima AFP'),
        ('profuturo', 'Profuturo AFP'),
        ('habitat_mixto', 'Habitat Mixta AFP'),
        ('integra_mixto', 'Integra Mixta AFP'),
        ('prima_mixto', 'Prima Mixta AFP'),
        ('profuturo_mixto', 'Profuturo Mixta AFP')
    ], string='AFP', groups="hr.group_hr_user")
    afp_id = fields.Many2one(
        comodel_name='afp',
        string='AFP',
        groups="hr.group_hr_user",
    )
    mixta = fields.Boolean(string='Mixta', groups="hr.group_hr_user")
    canasta_navidena = fields.Float(string='Canasta Navideña')
    vale_alimentos = fields.Float(string='Vale de Alimentos')
    por_ad_vac = fields.Float(string='% de 5ta para Adel. Vacaciones')
    subsidio_medico = fields.Float(string='Subsidio médico')
    eps = fields.Boolean(string='EPS')
    sueldo = fields.Monetary(
        string='Sueldo',
        compute='_compute_sueldo',
    )
    tipo_contrato = fields.Many2one(
        comodel_name='hr.contract.type',
        string='Tipo de contrato',
        compute='_compute_sueldo',
    )
    primer_apellido = fields.Char(string='Primer apellido')
    segundo_apellido = fields.Char(string='Segundo apellido')
    nombres = fields.Char(string='Nombres')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.user.company_id.currency_id,
    )
    carnet_afp = fields.Char(string='Carnet AFP')
    retjudp = fields.Boolean(string='Retención judicial porcentaje')
    retjudm = fields.Boolean(string='Retención Judicial monto')
    retjudp_monto = fields.Float(string='Porcentaje retención judicial')
    retjudm_monto = fields.Float(string='Monto retención judicial')

    monto_art_57 = fields.Monetary(
        string="Monto Art. 57°",
        help="Monto del Artículo 57° para la liquidación",
        currency_field='currency_id'
    )

    renta_5ta_art_57 = fields.Monetary(
        string="Renta 5ta Art. 57°",
        help="Monto de renta 5ta del Artículo 57°",
        currency_field='currency_id'
    )

    neto_art_57 = fields.Monetary(
        string="Neto Art. 57°",
        help="Monto neto después de la renta 5ta del Artículo 57°",
        currency_field='currency_id'
    )

    def _cron_actualizar_afp(self):
        employee_ids = self.search([])
        for employee_id in employee_ids:
            if employee_id.afp_asociado in ['habitat', 'habitat_mixto']:
                employee_id.afp_id = self.env.ref('hr_payroll_community.HABITAT_afp')
                if employee_id.afp_asociado == 'habitat_mixto':
                    employee_id.mixta = True
            if employee_id.afp_asociado in ['integra', 'integra_mixto']:
                employee_id.afp_id = self.env.ref('hr_payroll_community.INTEGRA_afp')
                if employee_id.afp_asociado == 'integra_mixto':
                    employee_id.mixta = True
            if employee_id.afp_asociado in ['prima', 'prima_mixto']:
                employee_id.afp_id = self.env.ref('hr_payroll_community.PRIMA_afp')
                if employee_id.afp_asociado == 'prima_mixto':
                    employee_id.mixta = True
            if employee_id.afp_asociado in ['profuturo', 'profuturo_mixto']:
                employee_id.afp_id = self.env.ref('hr_payroll_community.PROFUTURO_afp')
                if employee_id.afp_asociado == 'profuturo_mixto':
                    employee_id.mixta = True

    def periodo_vacacional_button_box_open_action(self):
        formview_ref = self.env.ref('hr_payroll_community.hr_periodo_vacacional_form_view', False)
        treeview_ref = self.env.ref('hr_payroll_community.hr_periodo_vacacional_tree_view', False)
        periodo_vacacional_ids = self.env['hr.periodo.vacacional'].search([
            ('employee_id', '=', self.id)
        ])
        return {
            'name': 'Periodos vacacionales',
            'view_mode': 'tree, form',
            'view_id': False,
            'res_model': 'hr.periodo.vacacional',
            'type': 'ir.actions.act_window',
            # 'target': 'current',
            'domain': [('id', 'in', periodo_vacacional_ids.ids)],
            'views': [(treeview_ref and treeview_ref.id or False, 'tree'),
                      (formview_ref and formview_ref.id or False, 'form')],
        }

    def reporte_periodo_vacacional(self):
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Reporte')

        employee_ids = self.search([])
        periodo_vacacional_ids = employee_ids.periodo_vacacional_ids
        ano_ids = periodo_vacacional_ids.ano_id.sorted('name')

        cabecera_style = wb.add_format({
            'font_name': 'Calibri',
            'font_size': 11,
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
        })
        fch_style = wb.add_format({
            'num_format': 'dd/mm/yyyy',
        })
        num_style = wb.add_format({
            'num_format': '0',
        })

        ws.merge_range('A1:A2', 'DNI', cabecera_style)
        ws.merge_range('B1:B2', 'Nombre del empleado', cabecera_style)
        ws.merge_range('C1:C2', 'Departamento', cabecera_style)
        ws.merge_range('D1:D2', 'Puesto de trabajo', cabecera_style)
        ws.merge_range('E1:E2', '1ra fecha del contrato', cabecera_style)

        for num, ano_id in enumerate(ano_ids):
            ws.merge_range(
                '{0}1:{1}1'.format(self.num2col(6 + num * 3), self.num2col(8 + num * 3)),
                'Periodo {0}'.format(ano_id.name),
                cabecera_style,
            )
            ws.write(1, 5 + num * 3, 'D. Gan.', cabecera_style)
            ws.write(1, 6 + num * 3, 'D. Goz.', cabecera_style)
            ws.write(1, 7 + num * 3, 'D. Dis.', cabecera_style)

        for num, employee_id in enumerate(employee_ids):
            ws.write(2 + num, 0, employee_id.identification_id)
            ws.write(2 + num, 1, employee_id.name)
            ws.write(2 + num, 2, employee_id.department_id.name)
            ws.write(2 + num, 3, employee_id.job_title)
            ws.write(2 + num, 4, employee_id.contract_id.first_contract_date, fch_style)
            for num_periodo, ano_id in enumerate(ano_ids):
                periodo_vacacional_id = employee_id.periodo_vacacional_ids.filtered(
                    lambda o: o.ano_id == ano_id
                )
                if periodo_vacacional_id:
                    ws.write(2 + num, 5 + num_periodo * 3, periodo_vacacional_id.ganados, num_style)
                    ws.write(2 + num, 6 + num_periodo * 3, periodo_vacacional_id.gozados, num_style)
                    ws.write(2 + num, 7 + num_periodo * 3, periodo_vacacional_id.disponibles, num_style)

        ws.set_column('A:A', 15)
        ws.set_column('B:B', 40)
        ws.set_column('C:C', 26)
        ws.set_column('D:D', 50)
        ws.set_column('E:E', 20)
        ws.set_column('F:ZZ', 7)

        wb.close()
        output.seek(0)
        data = output.read()

        if data:
            temporal_id = self.env['archivo.temporal'].create({
                'filecontent': base64.b64encode(data),
            })
            filename_field = 'Reporte periodo vacacional'

            if temporal_id:
                return {
                    'res_model': 'ir.actions.act_url',
                    'type': 'ir.actions.act_url',
                    'target': 'new',
                    'url': (
                        'web/content/?model=archivo.temporal'
                        '&id={0}'
                        '&filename_field={1}'
                        '&field=filecontent'
                        '&download=true'
                        '&filename={1}.xlsx'.format(
                            temporal_id.id,
                            filename_field
                        )
                    ),
                }
            else:
                raise UserError('Hubo un error en la descarga')

    # Funcion que convierte un número en la letra correspondiente a la columna en Excel
    # Ej. 2 --> "B"
    def num2col(self, n):
        string = ""
        while n > 0:
            n, remainder = divmod(n - 1, 26)
            string = chr(65 + remainder) + string
        return string