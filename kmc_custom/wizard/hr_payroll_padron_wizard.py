# -*- coding: utf-8 -*-
import base64
import io
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
import xlsxwriter

from odoo import models, fields, api
from odoo.exceptions import UserError


class HrEmployeePadronWizard(models.TransientModel):
    _name = 'hr.employee.padron.wizard'
    _description = 'Reporte de Padrón de Colaboradores'

    file = fields.Binary('Archivo')
    filename = fields.Char('Nombre del archivo')

    def generar_padron(self):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet('Padrón de Colaboradores')


        # Estilos
        bold = workbook.add_format({'bold': True})
        title_format = workbook.add_format({
            'bold': True, 'font_size': 20, 'align': 'center',
            'valign': 'vcenter'
        })
        date_format = workbook.add_format({'num_format': 'dd/mm/yyyy'})

        worksheet.merge_range('A1:AN1', 'PADRÓN DE EMPLEADOS', title_format)

        # Encabezados
        headers = [
            'Doc. de Identidad', 'Nombre Completo', 'Primer Apellido', 'Segundo Apellido', 'Nombres',
            'Género', 'Estado Civil', 'Nro Hijos', 'Categoría', 'Ubicación', 'Departamento',
            'Puesto de Trabajo', 'Primera Fecha de Contrato', 'Tiempo de Servicio',
            'Tipo de Contrato', 'Inicio de Contrato', 'Fin de Contrato', 'Salario Actual',
            'Asignación Familiar', 'Movilidad', 'Adelanto 1ra Quincena', 'Monto Ade 1Q S/.',
            'AFP o ONP', 'AFP Asignada', 'Tipo Comisión AFP', 'CUSSP',
            'Fecha Nacimiento', 'Mes Cumpleaños', 'Edad',
            'Banco Sueldo', 'Cuenta Sueldo', 'CCI Sueldo',
            'Banco CTS', 'Cuenta CTS', 'CCI CTS',
            'Horario Laboral', 'Horario Teórico',
            'Código Ocupación SUNAT', 'Ocupación SUNAT',
            'Celular Trabajo', 'Email Trabajo'
        ]
        worksheet.freeze_panes(6, 0)  # Fijar filas superiores
        worksheet.autofilter(5, 0, 5, len(headers) - 1)  # Fila de encabezado (fila 6)

        # Inicializa lista de longitudes por columna
        column_widths = [len(h) for h in headers]

        for col, h in enumerate(headers):
            worksheet.write(5, col, h, bold)

        for col, h in enumerate(headers):
            worksheet.write(5, col, h, bold)

            # Diccionarios para campos selection
        employee_model = self.env['hr.employee']
        gender_dict = dict(employee_model.fields_get(allfields=['gender'])['gender']['selection'])
        marital_dict = dict(employee_model.fields_get(allfields=['marital'])['marital']['selection'])
        categoria_dict = dict(employee_model.fields_get(allfields=['categoria_kmc'])['categoria_kmc']['selection'])
        ubicacion_dict = dict(employee_model.fields_get(allfields=['ubicacion'])['ubicacion']['selection'])

        # Datos
        employees = self.env['hr.employee'].search([('active', '=', True)])

        for row_idx, emp in enumerate(employees, start=6):
            contrato = emp.contract_id
            primer_contrato = self.env['hr.contract'].search([('employee_id', '=', emp.id)], order='date_start asc', limit=1)

            tiempo_servicio = relativedelta(date.today(), primer_contrato.date_start).years if primer_contrato.date_start else 0
            edad = relativedelta(date.today(), emp.birthday).years if emp.birthday else ''

            # Filtrar por tipo de cuenta
            cuenta_sueldo = emp.bank_account_ids.filtered(lambda b: b.hr_tipo_mov == 'SUELDO')[:1]
            cuenta_cts = emp.bank_account_ids.filtered(lambda b: b.hr_tipo_mov == 'CTS')[:1]
            nombre_horario = emp.resource_calendar_id.name or ''
            horario_teorico = ''

            if nombre_horario in ['48 HRS LABORALES-A', '48 HRS LABORALES-O']:
                horario_teorico = '47.50'
            elif nombre_horario in ['48 HRS LABORALES-P', '48 HRS LABORALES-S']:
                horario_teorico = '48.00'

            values = [
                emp.identification_id or '',
                emp.name or '',
                emp.primer_apellido or '',
                emp.segundo_apellido or '',
                emp.nombres or '',
                gender_dict.get(emp.gender, '') or '',
                marital_dict.get(emp.marital, '') or '',
                emp.children or 0,
                categoria_dict.get(emp.categoria_kmc, '') or '',
                ubicacion_dict.get(emp.ubicacion, '') or '',
                emp.department_id.name or '',
                emp.job_title or '',
                primer_contrato.date_start or '',
                tiempo_servicio,
                contrato.type_id.name or '',
                contrato.date_start or '',
                contrato.date_end or '',
                contrato.wage or 0,
                emp.asignacion_familiar or 0,
                emp.bono_movilidad or 0,
                f"{emp.ade1qp_monto}%" if emp.ade1qp_monto else 0,
                emp.ade1qm_monto if emp.ade1qm else '',
                emp.sistema_pension or '',
                emp.afp_id.name if emp.afp_id else 'ONP',
                'MIXTA' if emp.mixta else 'FLUJO',
                emp.carnet_afp or '',
                emp.birthday or '',
                emp.birthday.month if emp.birthday else '',
                edad,
                cuenta_sueldo.bank_id.name if cuenta_sueldo else '',
                cuenta_sueldo.acc_number if cuenta_sueldo else '',
                cuenta_sueldo.acc_cii if cuenta_sueldo else '',
                cuenta_cts.bank_id.name if cuenta_cts else '',
                cuenta_cts.acc_number if cuenta_cts else '',
                cuenta_cts.acc_cii if cuenta_cts else '',
                emp.resource_calendar_id.name or '',
                horario_teorico or '',
                '',  # Código ocupación SUNAT (pendiente si aplica)
                emp.ocupacion_sunat or '',
                emp.work_phone or '',
                emp.work_email or '',
            ]

            for col_idx, val in enumerate(values):
                if isinstance(val, date):
                    worksheet.write(row_idx, col_idx, val, date_format)
                    val_str = val.strftime('%d/%m/%Y')
                else:
                    worksheet.write(row_idx, col_idx, val)
                    val_str = str(val)

                # Actualiza ancho estimado si es más largo
                column_widths[col_idx] = max(column_widths[col_idx], len(val_str))

        # Ajustar anchos de columna
        for i, width in enumerate(column_widths):
            worksheet.set_column(i, i, width + 2)  # margen adicional

        workbook.close()
        output.seek(0)

        self.write({
            'file': base64.b64encode(output.read()),
            'filename': 'Padron_Colaboradores_%s.xlsx' % fields.Date.today()
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.employee.padron.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
