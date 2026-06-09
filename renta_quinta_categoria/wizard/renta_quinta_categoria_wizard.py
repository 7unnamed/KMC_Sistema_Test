# -*- coding: utf-8 -*-
import logging
import datetime
_logger=logging.getLogger(__name__)

from odoo import fields, models, api

MESES = {
    1: 'enero',
    2: 'febrero',
    3: 'marzo',
    4: 'abril',
    5: 'mayo',
    6: 'junio',
    7: 'julio',
    8: 'agosto',
    9: 'setiembre',
    10: 'octubre',
    11: 'noviembre',
    12: 'diciembre',
}

MESES_LISTA = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio','agosto', 'setiembre', 'octubre', 'noviembre', 'diciembre']


class RentaQuintaCategoriaWizard(models.TransientModel):
    _name = 'renta.quinta.categoria.wizard'
    _description = 'Asistente Renta de Quinta Categoría'

    empleado_ids = fields.Many2many('hr.employee', string='Empleados' , required=True)
    year = fields.Selection('_get_year_options', string='Año', required=True)

    @staticmethod
    def _get_year_options():
        current_year = datetime.datetime.now().year
        year_range = range(current_year - 10, current_year + 10)  # Obtén los años de 10 años anteriores y posteriores al año actual
        return [(str(year), str(year)) for year in year_range]

    def _get_bono_movilidad(self, payslip_lines, month):
        return 0
        # if month == 1:
        #     return 0
        # else:
            # regla_movilidad = self.env.ref('hr_payroll_community.hr_rule_BONOMOV').name
            # payslip_line_ids = payslip_lines.filtered(lambda l: l.name == regla_movilidad and l.amount > 0).sorted(lambda x: x.id, reverse=True)
            # if payslip_line_ids:
            #     return payslip_line_ids[0].amount
        # return 0

    def _get_bono_empleado_fijo(self, empleado, month, name):
        return 0

    def _get_valor_generico(self, empleado, month, name):
        if month > 1:
            mes_actual = MESES_LISTA[month - 1]
            mes_anterior = MESES_LISTA[month - 2]
            regla_quinta_id = self.env['renta.quinta.categoria'].search([
                ('empleado', '=', empleado.id),
                ('year', '=', self.year),
                ('concepto', '=', name)
            ])
            valor_mes_anterior = getattr(regla_quinta_id, mes_anterior, 0)
            regla_quinta_id.write({mes_actual: valor_mes_anterior})
            return valor_mes_anterior
        else:
            return 0

    def calcular_gratificacion(self, month, payslip_lines):
        sueldo = payslip_lines.employee_id.contract_id.wage
        asignacion_familiar = float(
            self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=113.0)
        )

        if payslip_lines.employee_id.asignacion_familiar:
            sueldo += asignacion_familiar

        _logger.info(
            f"📌 [calcular_gratificacion] 🔄 Llamado en MES: {month} | Empleado: {payslip_lines.employee_id.name} | Sueldo Base: {payslip_lines.employee_id.contract_id.wage} | Gratificación Calculada: {sueldo}")

        return sueldo

    def get_total(self, payslip_lines, month, name):
        """
           Calcula el total de acuerdo con el mes y el nombre de la regla salarial,
           dejando en 0 si el mes pertenece al periodo de otra empresa.
           """
        empleado = payslip_lines.employee_id

        if empleado.renta_quinta_rem_acumulada_otra_empresa > 0 and \
                empleado.renta_quinta_periodo_inicio and empleado.renta_quinta_periodo_fin:

            # Obtener la fecha de cierre del mes evaluado
            fecha_mes = datetime.date(int(self.year), month, 28)

            if empleado.renta_quinta_periodo_inicio <= fecha_mes <= empleado.renta_quinta_periodo_fin:
                return 0.0  # Mes dentro del periodo de otra empresa solciitado por orlando
        """
        Calcula el total de acuerdo con el mes y el nombre de la regla salarial.
        """
        # Obtener las reglas salariales necesarias
        regla_sueldo_basico = self.env.ref('hr_payroll_community.hr_rule_basic').name
        regla_sueldo_nominal = self.env.ref('hr_payroll_community.hr_salary_rule_SNOMINAL').name
        regla_gratificacion = self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').name
        regla_bono_extraordinario = self.env.ref('hr_payroll_community.hr_salary_rule_GRATBONIF').name
        regla_asignacion_familiar = self.env.ref('informacion_parientes.hr_rule_ASIG')
        regla_movilidad = self.env.ref('hr_payroll_community.hr_rule_BONOMOV').name
        regla_descarga_contenedor = self.env.ref('hr_payroll_community.hr_payslip_rule_BONCON').name
        regla_hhee = self.env.ref('hr_payroll_community.hr_rule_HE001').name
        regla_utilidad = self.env.ref('hr_payroll_community.hr_rule_UTILIDAD').name
        regla_bono_regular = self.env.ref('hr_payroll_community.hr_salary_rule_BONREG').name

        # Filtrar las líneas relevantes de nómina
        filtered_lines = payslip_lines.filtered(lambda l: l.slip_id.date_to.month == month and l.name == name)

        if not filtered_lines:
            if name == regla_gratificacion and month in [7, 12]:
                return self.sudo().calcular_gratificacion(month, payslip_lines)

            if name == regla_bono_extraordinario and month in [7, 12]:
                gratificacion = self.sudo().calcular_gratificacion(month, payslip_lines)
                bono_extraordinario_eps = gratificacion * (0.0675 if payslip_lines.employee_id.eps else 0.09)
                return bono_extraordinario_eps

            if name == regla_sueldo_basico:
                slip_id = payslip_lines.slip_id.filtered(lambda x: x.date_to.month == month)
                if slip_id:
                    sb_line_id = slip_id.line_ids.filtered(lambda x: x.salary_rule_id == regla_sueldo_basico)
                    return sb_line_id.total if sb_line_id else 0
                return payslip_lines.employee_id.contract_id.wage

            if name == regla_sueldo_nominal:
                slip_id = payslip_lines.slip_id.filtered(lambda x: x.date_to.month == month)
                return slip_id.sueldo_nominal if slip_id else payslip_lines.employee_id.contract_id.wage

            if name == regla_movilidad:
                return self._get_bono_movilidad(payslip_lines, month)

            if name in [regla_descarga_contenedor, regla_hhee]:
                return self._get_bono_empleado_fijo(payslip_lines.employee_id, month, name)

            if name == regla_bono_regular:
                return self._calculate_projected_bono_regular(payslip_lines, month, name)

            if name == regla_utilidad:
                return self._get_valor_generico(payslip_lines.employee_id, month, name)

            if name == regla_asignacion_familiar.name:
                if payslip_lines.employee_id.asignacion_familiar:
                    slip_id = payslip_lines.slip_id.filtered(lambda x: x.date_to.month == month)
                    if slip_id:
                        af_line_id = slip_id.line_ids.filtered(lambda x: x.salary_rule_id == regla_asignacion_familiar)
                        return af_line_id.total if af_line_id else 0
                    return 113.00
                return 0

            if not payslip_lines.filtered(lambda l: l.name == name).salary_rule_id.proyecta:
                return 0.0
            _logger.info(f"Calculando gratificación para {payslip_lines.employee_id.name} en el mes {month}")

        return sum(filtered_lines.mapped('total'))

    def _calculate_projected_bono_regular(self, payslip_lines, month, name):
        """
        Calcula el bono regular proyectado:
        - Para meses pasados, no modifica los valores.
        - Para el mes actual, asigna el bono proporcional si trabajó días parciales.
        - Para meses futuros, asigna el bono completo desde la ficha del empleado.
        """
        fecha_actual = datetime.datetime.now()
        mes_actual = fecha_actual.month
        año_actual = fecha_actual.year

        slip_dates = payslip_lines.slip_id.mapped('date_to')
        año_evaluado = slip_dates[0].year if slip_dates else año_actual

        # IGNORA MESES PASADOS!!!
        if año_evaluado < año_actual or (año_evaluado == año_actual and month < mes_actual):
            _logger.info(f"[Proyección Bono Regular] Ignorando mes {month}-{año_evaluado} (mes pasado).")
            return None  # Retornar None para no actualizar nada

        # NOMINA ACTUAL!!
        slips = payslip_lines.slip_id.filtered(
            lambda x: x.date_from.month == month and x.date_from.year == año_evaluado)

        # DIAS QUE SE TRABAJARON EN ESTE ME!S
        dias_trabajados = sum(slips.mapped('dias_trabajados')) or 0
        dias_totales_mes = 30  # Asumimos 30 días para calcular proporcionalidad

        # CALCULAR PROPORCIONAL!
        if month == mes_actual and año_evaluado == año_actual:
            empleado = payslip_lines.employee_id
            valor_bono_regular = empleado.bono_regular if hasattr(empleado, 'bono_regular') else 0.0

            if dias_trabajados > 0:
                bono_proporcional = (valor_bono_regular / dias_totales_mes) * dias_trabajados
                _logger.info(
                    f"[Proyección Bono Regular] Empleado: {empleado.name}, Mes Actual: {month}-{año_evaluado}, "
                    f"Días Trabajados: {dias_trabajados}, Bono Proporcional: {bono_proporcional}")
                return bono_proporcional
            else:
                _logger.info(
                    f"[Proyección Bono Regular] Empleado: {empleado.name}, Mes Actual: {month}-{año_evaluado}, "
                    f"Sin días trabajados. Asignando bono 0.")
                return 0.0

        empleado = payslip_lines.employee_id
        valor_bono_regular = empleado.bono_regular if hasattr(empleado, 'bono_regular') else 0.0

        _logger.info(f"[Proyección Bono Regular] Empleado: {empleado.name}, "
                     f"Mes Futuro: {month}-{año_evaluado}, Bono Regular: {valor_bono_regular}")

        return valor_bono_regular

    def cargar_datos(self):
        renta_quinta_categoria_obj = self.env['renta.quinta.categoria']

        regla_gratificacion = self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').name
        regla_vacaciones = self.env.ref('hr_payroll_community.hr_rule_VAC').name
        regla_bono_extraordinario = self.env.ref('hr_payroll_community.hr_salary_rule_GRATBONIF').name
        regla_descarga_contenedor = self.env.ref('hr_payroll_community.hr_payslip_rule_BONCON').name
        regla_hhee = self.env.ref('hr_payroll_community.hr_rule_HE001').name
        regla_utilidad = self.env.ref('hr_payroll_community.hr_rule_UTILIDAD').name
        regla_sueldo_nominal = self.env.ref('hr_payroll_community.hr_salary_rule_SNOMINAL').name
        regla_bono_regular = self.env.ref('hr_payroll_community.hr_salary_rule_BONREG').name

        for empleado in self.empleado_ids:
            payslip_lines = self.env['hr.payslip.line'].search([
                ('employee_id', '=', empleado.id),
                ('salary_rule_id.renta_quinta_categoria', '=', True)
            ]).filtered(
                lambda x: (x.slip_id.date_from.year == int(self.year) - 1 and x.slip_id.date_to.year == int(self.year)) or
                          (x.slip_id.date_from.year == int(self.year) and x.slip_id.date_to.year == int(self.year))
            )

            if payslip_lines:
                for line in payslip_lines:
                    renta_quinta = renta_quinta_categoria_obj.search([
                        ('empleado', '=', empleado.id),
                        ('year', '=', self.year),
                        ('concepto', '=', line.name)
                    ], limit=1)
                    if renta_quinta:
                        renta_quinta.write({'enero': self.get_total(payslip_lines, 1, line.name),})
                        renta_quinta.write({'febrero': self.get_total(payslip_lines, 2, line.name),})
                        renta_quinta.write({'marzo': self.get_total(payslip_lines, 3, line.name),})
                        renta_quinta.write({'abril': self.get_total(payslip_lines, 4, line.name),})
                        renta_quinta.write({'mayo': self.get_total(payslip_lines, 5, line.name),})
                        renta_quinta.write({'junio': self.get_total(payslip_lines, 6, line.name),})
                        renta_quinta.write({'julio': self.get_total(payslip_lines, 7, line.name),})
                        renta_quinta.write({'agosto': self.get_total(payslip_lines, 8, line.name),})
                        renta_quinta.write({'setiembre': self.get_total(payslip_lines, 9, line.name),})
                        renta_quinta.write({'octubre': self.get_total(payslip_lines, 10, line.name),})
                        renta_quinta.write({'noviembre': self.get_total(payslip_lines, 11, line.name),})
                        renta_quinta.write({'diciembre': self.get_total(payslip_lines, 12, line.name),})
                    else:
                        renta_quinta_categoria_obj.create({
                            'empleado': empleado.id,
                            'concepto': line.name,
                            'year': self.year,
                            'enero': self.get_total(payslip_lines, 1, line.name),
                            'febrero': self.get_total(payslip_lines, 2, line.name),
                            'marzo': self.get_total(payslip_lines, 3, line.name),
                            'abril': self.get_total(payslip_lines, 4, line.name),
                            'mayo': self.get_total(payslip_lines, 5, line.name),
                            'junio': self.get_total(payslip_lines, 6, line.name),
                            'julio': self.get_total(payslip_lines, 7, line.name),
                            'agosto': self.get_total(payslip_lines, 8, line.name),
                            'setiembre': self.get_total(payslip_lines, 9, line.name),
                            'octubre': self.get_total(payslip_lines, 10, line.name),
                            'noviembre': self.get_total(payslip_lines, 11, line.name),
                            'diciembre': self.get_total(payslip_lines, 12, line.name),
                        })
            else:
                salary_rule_ids = self.env['hr.salary.rule'].search([
                    ('renta_quinta_categoria', '=', True),
                ])
                for line in salary_rule_ids:
                    renta_quinta = renta_quinta_categoria_obj.search([
                        ('empleado', '=', empleado.id),
                        ('year', '=', self.year),
                        ('concepto', '=', line.name)
                    ], limit=1)
                    if renta_quinta:
                        renta_quinta.write({
                            'enero': self.get_total(payslip_lines, 1, line.name),
                            'febrero': self.get_total(payslip_lines, 2, line.name),
                            'marzo': self.get_total(payslip_lines, 3, line.name),
                            'abril': self.get_total(payslip_lines, 4, line.name),
                            'mayo': self.get_total(payslip_lines, 5, line.name),
                            'junio': self.get_total(payslip_lines, 6, line.name),
                            'julio': self.get_total(payslip_lines, 7, line.name),
                            'agosto': self.get_total(payslip_lines, 8, line.name),
                            'setiembre': self.get_total(payslip_lines, 9, line.name),
                            'octubre': self.get_total(payslip_lines, 10, line.name),
                            'noviembre': self.get_total(payslip_lines, 11, line.name),
                            'diciembre': self.get_total(payslip_lines, 12, line.name),
                        })
                    else:
                        renta_quinta_categoria_obj.create({
                            'empleado': empleado.id,
                            'concepto': line.name,
                            'year': self.year,
                            'enero': self.get_total(payslip_lines, 1, line.name),
                            'febrero': self.get_total(payslip_lines, 2, line.name),
                            'marzo': self.get_total(payslip_lines, 3, line.name),
                            'abril': self.get_total(payslip_lines, 4, line.name),
                            'mayo': self.get_total(payslip_lines, 5, line.name),
                            'junio': self.get_total(payslip_lines, 6, line.name),
                            'julio': self.get_total(payslip_lines, 7, line.name),
                            'agosto': self.get_total(payslip_lines, 8, line.name),
                            'setiembre': self.get_total(payslip_lines, 9, line.name),
                            'octubre': self.get_total(payslip_lines, 10, line.name),
                            'noviembre': self.get_total(payslip_lines, 11, line.name),
                            'diciembre': self.get_total(payslip_lines, 12, line.name),
                        })

            # Verificar si falta el concepto "Gratificación" y agregarlo o actualizarlo
            gratificacion = renta_quinta_categoria_obj.search([
                ('empleado', '=', empleado.id),
                ('year', '=', self.year),
                ('concepto', '=', regla_gratificacion)
            ])
            if gratificacion:
                gratificacion.write({
                    'enero': self.get_total(payslip_lines, 1, regla_gratificacion),
                    'febrero': self.get_total(payslip_lines, 2, regla_gratificacion),
                    'marzo': self.get_total(payslip_lines, 3, regla_gratificacion),
                    'abril': self.get_total(payslip_lines, 4, regla_gratificacion),
                    'mayo': self.get_total(payslip_lines, 5, regla_gratificacion),
                    'junio': self.get_total(payslip_lines, 6, regla_gratificacion),
                    'julio': self.get_total(payslip_lines, 7, regla_gratificacion),
                    'agosto': self.get_total(payslip_lines, 8, regla_gratificacion),
                    'setiembre': self.get_total(payslip_lines, 9, regla_gratificacion),
                    'octubre': self.get_total(payslip_lines, 10, regla_gratificacion),
                    'noviembre': self.get_total(payslip_lines, 11, regla_gratificacion),
                    'diciembre': self.get_total(payslip_lines, 12, regla_gratificacion),
                })
            else:
                payslip_gratificacion = payslip_lines.filtered(lambda l: l.name == regla_gratificacion)
                if not payslip_gratificacion:
                    renta_quinta_categoria_obj.create({
                        'empleado': empleado.id,
                        'concepto': regla_gratificacion,
                        'year': self.year,
                        'enero': self.get_total(payslip_lines, 1, regla_gratificacion),
                        'febrero': self.get_total(payslip_lines, 2, regla_gratificacion),
                        'marzo': self.get_total(payslip_lines, 3, regla_gratificacion),
                        'abril': self.get_total(payslip_lines, 4, regla_gratificacion),
                        'mayo': self.get_total(payslip_lines, 5, regla_gratificacion),
                        'junio': self.get_total(payslip_lines, 6, regla_gratificacion),
                        'julio': self.get_total(payslip_lines, 7, regla_gratificacion),
                        'agosto': self.get_total(payslip_lines, 8, regla_gratificacion),
                        'setiembre': self.get_total(payslip_lines, 9, regla_gratificacion),
                        'octubre': self.get_total(payslip_lines, 10, regla_gratificacion),
                        'noviembre': self.get_total(payslip_lines, 11, regla_gratificacion),
                        'diciembre': self.get_total(payslip_lines, 12, regla_gratificacion),
                    })

            # Verificar si falta el concepto "Vacaciones" y agregarlo o actualizarlo
            if self.env.ref('hr_payroll_community.hr_rule_VAC').proyecta:
                vacaciones = renta_quinta_categoria_obj.search([
                    ('empleado', '=', empleado.id),
                    ('year', '=', self.year),
                    ('concepto', '=', regla_vacaciones)
                ])
                if vacaciones:
                    vacaciones.write({
                        'enero': self.get_total(payslip_lines, 1, regla_vacaciones),
                        'febrero': self.get_total(payslip_lines, 2, regla_vacaciones),
                        'marzo': self.get_total(payslip_lines, 3, regla_vacaciones),
                        'abril': self.get_total(payslip_lines, 4, regla_vacaciones),
                        'mayo': self.get_total(payslip_lines, 5, regla_vacaciones),
                        'junio': self.get_total(payslip_lines, 6, regla_vacaciones),
                        'julio': self.get_total(payslip_lines, 7, regla_vacaciones),
                        'agosto': self.get_total(payslip_lines, 8, regla_vacaciones),
                        'setiembre': self.get_total(payslip_lines, 9, regla_vacaciones),
                        'octubre': self.get_total(payslip_lines, 10, regla_vacaciones),
                        'noviembre': self.get_total(payslip_lines, 11, regla_vacaciones),
                        'diciembre': self.get_total(payslip_lines, 12, regla_vacaciones),
                    })
                if not vacaciones:
                    payslip_vacaciones = payslip_lines.filtered(lambda l: l.name == regla_vacaciones)
                    if not payslip_vacaciones:
                        renta_quinta_categoria_obj.create({
                            'empleado': empleado.id,
                            'concepto': regla_vacaciones,
                            'year': self.year,
                            'enero': self.get_total(payslip_lines, 1, regla_vacaciones),
                            'febrero': self.get_total(payslip_lines, 2, regla_vacaciones),
                            'marzo': self.get_total(payslip_lines, 3, regla_vacaciones),
                            'abril': self.get_total(payslip_lines, 4, regla_vacaciones),
                            'mayo': self.get_total(payslip_lines, 5, regla_vacaciones),
                            'junio': self.get_total(payslip_lines, 6, regla_vacaciones),
                            'julio': self.get_total(payslip_lines, 7, regla_vacaciones),
                            'agosto': self.get_total(payslip_lines, 8, regla_vacaciones),
                            'setiembre': self.get_total(payslip_lines, 9, regla_vacaciones),
                            'octubre': self.get_total(payslip_lines, 10, regla_vacaciones),
                            'noviembre': self.get_total(payslip_lines, 11, regla_vacaciones),
                            'diciembre': self.get_total(payslip_lines, 12, regla_vacaciones),
                        })

            # Verificar si falta el concepto "Bono Extraordinario" y agregarlo o actualizarlo
            if self.env.ref('hr_payroll_community.hr_salary_rule_GRATBONIF').proyecta:
                bono_extraordinario = renta_quinta_categoria_obj.search([
                    ('empleado', '=', empleado.id),
                    ('year', '=', self.year),
                    ('concepto', '=', regla_bono_extraordinario)
                ])
                if bono_extraordinario:
                    bono_extraordinario.write({
                        'enero': self.get_total(payslip_lines, 1, regla_bono_extraordinario),
                        'febrero': self.get_total(payslip_lines, 2, regla_bono_extraordinario),
                        'marzo': self.get_total(payslip_lines, 3, regla_bono_extraordinario),
                        'abril': self.get_total(payslip_lines, 4, regla_bono_extraordinario),
                        'mayo': self.get_total(payslip_lines, 5, regla_bono_extraordinario),
                        'junio': self.get_total(payslip_lines, 6, regla_bono_extraordinario),
                        'julio': self.get_total(payslip_lines, 7, regla_bono_extraordinario),
                        'agosto': self.get_total(payslip_lines, 8, regla_bono_extraordinario),
                        'setiembre': self.get_total(payslip_lines, 9, regla_bono_extraordinario),
                        'octubre': self.get_total(payslip_lines, 10, regla_bono_extraordinario),
                        'noviembre': self.get_total(payslip_lines, 11, regla_bono_extraordinario),
                        'diciembre': self.get_total(payslip_lines, 12, regla_bono_extraordinario),
                    })
                else:
                    payslip_bono_extraordinario = payslip_lines.filtered(lambda l: l.name == regla_bono_extraordinario)
                    if not payslip_bono_extraordinario:
                        renta_quinta_categoria_obj.create({
                            'empleado': empleado.id,
                            'concepto': regla_bono_extraordinario,
                            'year': self.year,
                            'enero': self.get_total(payslip_lines, 1, regla_bono_extraordinario),
                            'febrero': self.get_total(payslip_lines, 2, regla_bono_extraordinario),
                            'marzo': self.get_total(payslip_lines, 3, regla_bono_extraordinario),
                            'abril': self.get_total(payslip_lines, 4, regla_bono_extraordinario),
                            'mayo': self.get_total(payslip_lines, 5, regla_bono_extraordinario),
                            'junio': self.get_total(payslip_lines, 6, regla_bono_extraordinario),
                            'julio': self.get_total(payslip_lines, 7, regla_bono_extraordinario),
                            'agosto': self.get_total(payslip_lines, 8, regla_bono_extraordinario),
                            'setiembre': self.get_total(payslip_lines, 9, regla_bono_extraordinario),
                            'octubre': self.get_total(payslip_lines, 10, regla_bono_extraordinario),
                            'noviembre': self.get_total(payslip_lines, 11, regla_bono_extraordinario),
                            'diciembre': self.get_total(payslip_lines, 12, regla_bono_extraordinario),
                        })

            # Verificar si falta el concepto "Bono por Descarga Contenedor" y agregarlo o actualizarlo
            if self.env.ref('hr_payroll_community.hr_payslip_rule_BONCON').proyecta:
                descarga_contenedor = renta_quinta_categoria_obj.search([
                    ('empleado', '=', empleado.id),
                    ('year', '=', self.year),
                    ('concepto', '=', regla_descarga_contenedor)
                ])
                if descarga_contenedor:
                    descarga_contenedor.write({
                        'enero': self.get_total(payslip_lines, 1, regla_descarga_contenedor),
                        'febrero': self.get_total(payslip_lines, 2, regla_descarga_contenedor),
                        'marzo': self.get_total(payslip_lines, 3, regla_descarga_contenedor),
                        'abril': self.get_total(payslip_lines, 4, regla_descarga_contenedor),
                        'mayo': self.get_total(payslip_lines, 5, regla_descarga_contenedor),
                        'junio': self.get_total(payslip_lines, 6, regla_descarga_contenedor),
                        'julio': self.get_total(payslip_lines, 7, regla_descarga_contenedor),
                        'agosto': self.get_total(payslip_lines, 8, regla_descarga_contenedor),
                        'setiembre': self.get_total(payslip_lines, 9, regla_descarga_contenedor),
                        'octubre': self.get_total(payslip_lines, 10, regla_descarga_contenedor),
                        'noviembre': self.get_total(payslip_lines, 11, regla_descarga_contenedor),
                        'diciembre': self.get_total(payslip_lines, 12, regla_descarga_contenedor),
                    })
                else:
                    payslip_descarga_contenedor = payslip_lines.filtered(
                        lambda l: l.name == regla_descarga_contenedor)
                    if not payslip_descarga_contenedor:
                        renta_quinta_categoria_obj.create({
                            'empleado': empleado.id,
                            'concepto': regla_descarga_contenedor,
                            'year': self.year,
                            'enero': self.get_total(payslip_lines, 1, regla_descarga_contenedor),
                            'febrero': self.get_total(payslip_lines, 2, regla_descarga_contenedor),
                            'marzo': self.get_total(payslip_lines, 3, regla_descarga_contenedor),
                            'abril': self.get_total(payslip_lines, 4, regla_descarga_contenedor),
                            'mayo': self.get_total(payslip_lines, 5, regla_descarga_contenedor),
                            'junio': self.get_total(payslip_lines, 6, regla_descarga_contenedor),
                            'julio': self.get_total(payslip_lines, 7, regla_descarga_contenedor),
                            'agosto': self.get_total(payslip_lines, 8, regla_descarga_contenedor),
                            'setiembre': self.get_total(payslip_lines, 9, regla_descarga_contenedor),
                            'octubre': self.get_total(payslip_lines, 10, regla_descarga_contenedor),
                            'noviembre': self.get_total(payslip_lines, 11, regla_descarga_contenedor),
                            'diciembre': self.get_total(payslip_lines, 12, regla_descarga_contenedor),
                        })

            # Verificar si falta el concepto "HHEE" y agregarlo o actualizarlo
            if self.env.ref('hr_payroll_community.hr_rule_HE001').proyecta:
                descarga_contenedor = renta_quinta_categoria_obj.search([
                    ('empleado', '=', empleado.id),
                    ('year', '=', self.year),
                    ('concepto', '=', regla_hhee)
                ])
                if descarga_contenedor:
                    descarga_contenedor.write({
                        'enero': self.get_total(payslip_lines, 1, regla_hhee),
                        'febrero': self.get_total(payslip_lines, 2, regla_hhee),
                        'marzo': self.get_total(payslip_lines, 3, regla_hhee),
                        'abril': self.get_total(payslip_lines, 4, regla_hhee),
                        'mayo': self.get_total(payslip_lines, 5, regla_hhee),
                        'junio': self.get_total(payslip_lines, 6, regla_hhee),
                        'julio': self.get_total(payslip_lines, 7, regla_hhee),
                        'agosto': self.get_total(payslip_lines, 8, regla_hhee),
                        'setiembre': self.get_total(payslip_lines, 9, regla_hhee),
                        'octubre': self.get_total(payslip_lines, 10, regla_hhee),
                        'noviembre': self.get_total(payslip_lines, 11, regla_hhee),
                        'diciembre': self.get_total(payslip_lines, 12, regla_hhee),
                    })
                else:
                    payslip_descarga_contenedor = payslip_lines.filtered(
                        lambda l: l.name == regla_hhee)
                    if not payslip_descarga_contenedor:
                        renta_quinta_categoria_obj.create({
                            'empleado': empleado.id,
                            'concepto': regla_hhee,
                            'year': self.year,
                            'enero': self.get_total(payslip_lines, 1, regla_hhee),
                            'febrero': self.get_total(payslip_lines, 2, regla_hhee),
                            'marzo': self.get_total(payslip_lines, 3, regla_hhee),
                            'abril': self.get_total(payslip_lines, 4, regla_hhee),
                            'mayo': self.get_total(payslip_lines, 5, regla_hhee),
                            'junio': self.get_total(payslip_lines, 6, regla_hhee),
                            'julio': self.get_total(payslip_lines, 7, regla_hhee),
                            'agosto': self.get_total(payslip_lines, 8, regla_hhee),
                            'setiembre': self.get_total(payslip_lines, 9, regla_hhee),
                            'octubre': self.get_total(payslip_lines, 10, regla_hhee),
                            'noviembre': self.get_total(payslip_lines, 11, regla_hhee),
                            'diciembre': self.get_total(payslip_lines, 12, regla_hhee),
                        })

            # Verificar si falta el concepto "Utilidades" y agregarlo o actualizarlo
            if self.env.ref('hr_payroll_community.hr_rule_UTILIDAD').proyecta:
                descarga_contenedor = renta_quinta_categoria_obj.search([
                    ('empleado', '=', empleado.id),
                    ('year', '=', self.year),
                    ('concepto', '=', regla_utilidad)
                ])
                if descarga_contenedor:
                    descarga_contenedor.write({
                        'enero': self.get_total(payslip_lines, 1, regla_utilidad),
                        'febrero': self.get_total(payslip_lines, 2, regla_utilidad),
                        'marzo': self.get_total(payslip_lines, 3, regla_utilidad),
                        'abril': self.get_total(payslip_lines, 4, regla_utilidad),
                        'mayo': self.get_total(payslip_lines, 5, regla_utilidad),
                        'junio': self.get_total(payslip_lines, 6, regla_utilidad),
                        'julio': self.get_total(payslip_lines, 7, regla_utilidad),
                        'agosto': self.get_total(payslip_lines, 8, regla_utilidad),
                        'setiembre': self.get_total(payslip_lines, 9, regla_utilidad),
                        'octubre': self.get_total(payslip_lines, 10, regla_utilidad),
                        'noviembre': self.get_total(payslip_lines, 11, regla_utilidad),
                        'diciembre': self.get_total(payslip_lines, 12, regla_utilidad),
                    })
                else:
                    payslip_descarga_contenedor = payslip_lines.filtered(
                        lambda l: l.name == regla_utilidad)
                    if not payslip_descarga_contenedor:
                        renta_quinta_categoria_obj.create({
                            'empleado': empleado.id,
                            'concepto': regla_utilidad,
                            'year': self.year,
                            'enero': self.get_total(payslip_lines, 1, regla_utilidad),
                            'febrero': self.get_total(payslip_lines, 2, regla_utilidad),
                            'marzo': self.get_total(payslip_lines, 3, regla_utilidad),
                            'abril': self.get_total(payslip_lines, 4, regla_utilidad),
                            'mayo': self.get_total(payslip_lines, 5, regla_utilidad),
                            'junio': self.get_total(payslip_lines, 6, regla_utilidad),
                            'julio': self.get_total(payslip_lines, 7, regla_utilidad),
                            'agosto': self.get_total(payslip_lines, 8, regla_utilidad),
                            'setiembre': self.get_total(payslip_lines, 9, regla_utilidad),
                            'octubre': self.get_total(payslip_lines, 10, regla_utilidad),
                            'noviembre': self.get_total(payslip_lines, 11, regla_utilidad),
                            'diciembre': self.get_total(payslip_lines, 12, regla_utilidad),
                        })

            if self.env.ref('hr_payroll_community.hr_salary_rule_SNOMINAL').proyecta:
                sueldo_nominal = renta_quinta_categoria_obj.search([
                    ('empleado', '=', empleado.id),
                    ('year', '=', self.year),
                    ('concepto', '=', regla_sueldo_nominal)
                ])
                if sueldo_nominal:
                    sueldo_nominal.write({
                        'enero': self.get_total(payslip_lines, 1, regla_sueldo_nominal),
                        'febrero': self.get_total(payslip_lines, 2, regla_sueldo_nominal),
                        'marzo': self.get_total(payslip_lines, 3, regla_sueldo_nominal),
                        'abril': self.get_total(payslip_lines, 4, regla_sueldo_nominal),
                        'mayo': self.get_total(payslip_lines, 5, regla_sueldo_nominal),
                        'junio': self.get_total(payslip_lines, 6, regla_sueldo_nominal),
                        'julio': self.get_total(payslip_lines, 7, regla_sueldo_nominal),
                        'agosto': self.get_total(payslip_lines, 8, regla_sueldo_nominal),
                        'setiembre': self.get_total(payslip_lines, 9, regla_sueldo_nominal),
                        'octubre': self.get_total(payslip_lines, 10, regla_sueldo_nominal),
                        'noviembre': self.get_total(payslip_lines, 11, regla_sueldo_nominal),
                        'diciembre': self.get_total(payslip_lines, 12, regla_sueldo_nominal),
                    })
                else:
                    payslip_sueldo_nominal = payslip_lines.filtered(
                        lambda l: l.name == regla_sueldo_nominal)
                    if not payslip_sueldo_nominal:
                        renta_quinta_categoria_obj.create({
                            'empleado': empleado.id,
                            'concepto': regla_sueldo_nominal,
                            'year': self.year,
                            'enero': self.get_total(payslip_lines, 1, regla_sueldo_nominal),
                            'febrero': self.get_total(payslip_lines, 2, regla_sueldo_nominal),
                            'marzo': self.get_total(payslip_lines, 3, regla_sueldo_nominal),
                            'abril': self.get_total(payslip_lines, 4, regla_sueldo_nominal),
                            'mayo': self.get_total(payslip_lines, 5, regla_sueldo_nominal),
                            'junio': self.get_total(payslip_lines, 6, regla_sueldo_nominal),
                            'julio': self.get_total(payslip_lines, 7, regla_sueldo_nominal),
                            'agosto': self.get_total(payslip_lines, 8, regla_sueldo_nominal),
                            'setiembre': self.get_total(payslip_lines, 9, regla_sueldo_nominal),
                            'octubre': self.get_total(payslip_lines, 10, regla_sueldo_nominal),
                            'noviembre': self.get_total(payslip_lines, 11, regla_sueldo_nominal),
                            'diciembre': self.get_total(payslip_lines, 12, regla_sueldo_nominal),
                        })

            if self.env.ref('hr_payroll_community.hr_salary_rule_BONREG').proyecta:
                bono_regular = renta_quinta_categoria_obj.search([
                    ('empleado', '=', empleado.id),
                    ('year', '=', self.year),
                    ('concepto', '=', regla_bono_regular)
                ])
                if bono_regular:
                    bono_regular.write({
                        'enero': self.get_total(payslip_lines, 1, regla_bono_regular),
                        'febrero': self.get_total(payslip_lines, 2, regla_bono_regular),
                        'marzo': self.get_total(payslip_lines, 3, regla_bono_regular),
                        'abril': self.get_total(payslip_lines, 4, regla_bono_regular),
                        'mayo': self.get_total(payslip_lines, 5, regla_bono_regular),
                        'junio': self.get_total(payslip_lines, 6, regla_bono_regular),
                        'julio': self.get_total(payslip_lines, 7, regla_bono_regular),
                        'agosto': self.get_total(payslip_lines, 8, regla_bono_regular),
                        'setiembre': self.get_total(payslip_lines, 9, regla_bono_regular),
                        'octubre': self.get_total(payslip_lines, 10, regla_bono_regular),
                        'noviembre': self.get_total(payslip_lines, 11, regla_bono_regular),
                        'diciembre': self.get_total(payslip_lines, 12, regla_bono_regular),
                    })
                else:
                    payslip_bono_regular = payslip_lines.filtered(
                        lambda l: l.name == regla_bono_regular)
                    if not payslip_bono_regular:
                        renta_quinta_categoria_obj.create({
                            'empleado': empleado.id,
                            'concepto': regla_bono_regular,
                            'year': self.year,
                            'enero': self.get_total(payslip_lines, 1, regla_bono_regular),
                            'febrero': self.get_total(payslip_lines, 2, regla_bono_regular),
                            'marzo': self.get_total(payslip_lines, 3, regla_bono_regular),
                            'abril': self.get_total(payslip_lines, 4, regla_bono_regular),
                            'mayo': self.get_total(payslip_lines, 5, regla_bono_regular),
                            'junio': self.get_total(payslip_lines, 6, regla_bono_regular),
                            'julio': self.get_total(payslip_lines, 7, regla_bono_regular),
                            'agosto': self.get_total(payslip_lines, 8, regla_bono_regular),
                            'setiembre': self.get_total(payslip_lines, 9, regla_bono_regular),
                            'octubre': self.get_total(payslip_lines, 10, regla_bono_regular),
                            'noviembre': self.get_total(payslip_lines, 11, regla_bono_regular),
                            'diciembre': self.get_total(payslip_lines, 12, regla_bono_regular),
                        })

            self.remuneracion_variable(empleado)

        return {
            'name': 'Renta de Quinta Categoría',
            'type': 'ir.actions.act_window',
            'res_model': 'renta.quinta.categoria',
            'view_mode': 'tree,form',
            'context': {'group_by': 'empleado'},
            'target': 'main',
        }

    def remuneracion_variable(self, empleado):
        return
