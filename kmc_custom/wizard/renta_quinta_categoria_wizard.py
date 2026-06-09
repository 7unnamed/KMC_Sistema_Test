# -*- coding: utf-8 -*-

from datetime import date
import dateutil.parser
import math

from dateutil.relativedelta import relativedelta
import logging
_logger = logging.getLogger(__name__)

from odoo import fields, models, api

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio','agosto', 'setiembre', 'octubre', 'noviembre', 'diciembre']


class RentaQuintaCategoriaWizard(models.TransientModel):
    _inherit = 'renta.quinta.categoria.wizard'

    aplicar_casuistica_rem_variable = fields.Boolean(
        string='Aplicar casuística Rem. Variable (solo seleccionados)',
        help="Si está activo, la casuística especial de proyección se aplicará únicamente a los empleados seleccionados."
    )

    def _get_bono_movilidad(self, payslip_lines, month):
        return payslip_lines.employee_id.bono_movilidad

    def _get_bono_empleado_fijo(self, empleado, month, name):
        if empleado.categoria_kmc == 'empleado_fijo':
            if month > 1:
                mes_actual = MESES[month - 1]
                mes_anterior = MESES[month - 2]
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

    # def calcular_gratificacion(self, month, payslip_lines):
    #     # CAMBIO SOLICITADO POR ORLANDO: 28/08/2024
    #     # NO SE HA PROBADO: PIDIERON CAMBIO, PARA QUE EN JULIO SE MUESTRE LA GRATI DE DICIMBRE DEL
    #     # ANO ANTERIOR Y SE PROYECTE TB A DICIEMBRE DE ESTE ANO
    #     fch_ingreso = payslip_lines.employee_id.contract_id.first_contract_date or date.min
    #     gratificacion = payslip_lines.employee_id.contract_id.wage
    #
    #     asignacion_familiar = float(
    #         self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=113.0)
    #     )
    #
    #     if payslip_lines.employee_id.asignacion_familiar:
    #         gratificacion += asignacion_familiar
    #
    #     if month in [8, 12]:
    #         # SI INGRESO DESPUES DEL 14 DE DICIEMBRE, NO RECIBE GRATI EN DICIEMBRE
    #         fch_maxima = dateutil.parser.parse('{0}-12-14'.format(self.year)).date()
    #         if fch_ingreso > fch_maxima:
    #             return 0
    #         payslip_line_ids = self.env['hr.payslip.line'].search([
    #             ('employee_id', '=', payslip_lines.employee_id.id),
    #             ('slip_id.date_to', '>', '{0}-07-01'.format(self.year)),
    #             ('slip_id.date_to', '<=', '{0}-07-31'.format(self.year)),
    #             ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
    #         ])
    #         if payslip_line_ids:
    #             gratificacion_anterior = payslip_line_ids.total
    #             if gratificacion > gratificacion_anterior:
    #                 return gratificacion
    #             return gratificacion_anterior
    #     elif month in [1, 7]:
    #         # SI INGRESO DESPUES DEL 14 DE JULIO, NO RECIBE GRATI EN JULIO
    #         fch_maxima = dateutil.parser.parse('{0}-07-14'.format(self.year)).date()
    #         if fch_ingreso > fch_maxima:
    #             return 0
    #         ano_anterior = str(int(self.year) - 1)
    #         payslip_line_ids = self.env['hr.payslip.line'].search([
    #             ('employee_id', '=', payslip_lines.employee_id.id),
    #             ('slip_id.date_to', '>', '{0}-12-01'.format(ano_anterior)),
    #             ('slip_id.date_to', '<=', '{0}-12-31'.format(ano_anterior)),
    #             ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
    #         ])
    #         if payslip_line_ids:
    #             gratificacion_anterior = payslip_line_ids.total
    #             if gratificacion > gratificacion_anterior:
    #                 return gratificacion
    #             return gratificacion_anterior
    #
    #     return gratificacion

    def calcular_gratificacion(self, month, payslip_lines):
        fch_ingreso = payslip_lines.employee_id.contract_id.first_contract_date or date.min
        gratificacion = payslip_lines.employee_id.contract_id.wage

        asignacion_familiar = float(
            self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=113.0)
        )

        if payslip_lines.employee_id.asignacion_familiar:
            gratificacion += asignacion_familiar

        # # ─────────────────────────────────────────────────────────────
        # # ▶ INSERTAR AQUÍ (sin tocar nada de abajo)
        # #   Usa el flag persistente del EMPLEADO para activar la casuística.
        # is_var = (payslip_lines.employee_id.categoria_kmc == 'empleado_variable')
        # flag_emp = bool(getattr(payslip_lines.employee_id, 'apply_rem_variable_casuistica', False))
        # # Si quieres seguir aceptando tu flag anterior también:
        # flag_emp = flag_emp or bool(getattr(payslip_lines.employee_id, 'special_5ta_calculation', False))

        # if is_var and flag_emp:
        #     # Recalcula según tu casuística especial
        #     base = payslip_lines.employee_id.contract_id.wage
        #     af = asignacion_familiar if payslip_lines.employee_id.asignacion_familiar else 0.0
        #     gratificacion = base + af
        #     _logger.info(
        #         f"📌 [calcular_gratificacion] 5ta especial (flag empleado) para {payslip_lines.employee_id.name}: {gratificacion}"
        #     )
        #     # Mantén el mismo comportamiento que tenías: solo “fija” en julio/diciembre
        #     if month in (7, 12):
        #         return gratificacion

        # CALCULO ESPECIAL PARA EMPLEADO VARIABLE CON CHECK ACTIVADO
        if payslip_lines.employee_id.categoria_kmc == 'empleado_variable' and payslip_lines.employee_id.special_5ta_calculation:
            gratificacion = payslip_lines.employee_id.contract_id.wage + asignacion_familiar
            _logger.info(
                f"📌 [calcular_gratificacion] Cálculo especial de 5ta para {payslip_lines.employee_id.name}: Sueldo Base + Asignación Familiar = {gratificacion}")
            # Si es julio o diciembre, aplicamos ese cálculo y terminamos aquí
            if month == 7 or month == 12:
                return gratificacion



        # CALCULO PARA JULIO
        if month == 7:
            fch_maxima = dateutil.parser.parse(f"{self.year}-07-14").date()
            # if fch_ingreso < fch_maxima: que raro! esto por alguna razon funcionaba el año pasado aunque no tiene logica.
            if fch_ingreso > fch_maxima:
                _logger.warning(
                    f"⚠️ [Grati Julio] {payslip_lines.employee_id.name} ingresó el {fch_ingreso.strftime('%d/%m/%Y')}. No corresponde gratificación de julio.")
                return 0

            ano_anterior = str(int(self.year) - 1)
            payslip_line_ids = self.env['hr.payslip.line'].search([
                ('employee_id', '=', payslip_lines.employee_id.id),
                ('slip_id.date_to', '>=', f"{ano_anterior}-12-01"),
                ('slip_id.date_to', '<=', f"{ano_anterior}-12-31"),
                ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
            ])

            gratificacion_anterior = sum(payslip_line_ids.mapped('total')) if payslip_line_ids else 0.0

            # 🔥 Asegurar que la gratificación se actualiza correctamente
            if payslip_lines.employee_id.categoria_kmc == 'empleado_variable' and gratificacion_anterior:
                gratificacion = gratificacion_anterior  # 🛠️ Sobrescribimos gratificación con el último valor válido

            _logger.info(
                f"📌 [calcular_gratificacion] Julio {self.year}: Grati Diciembre Año Anterior: {gratificacion_anterior} | Registros encontrados: {len(payslip_line_ids)}")
            _logger.debug(f"🔎 Registros encontrados en diciembre del año anterior: {payslip_line_ids}")

            return max(gratificacion, gratificacion_anterior)

        # 🔴 CALCULO PARA DICIEMBRE
        if month == 12:
            fch_maxima = dateutil.parser.parse(f"{self.year}-12-14").date()
            if fch_ingreso > fch_maxima:
                return 0

            # 💡 Lógica diferenciada para empleados variables y otros empleados
            if payslip_lines.employee_id.categoria_kmc != 'empleado_variable':
                # Si NO es empleado variable, buscamos la grati de julio de este mismo año
                ano_anterior = str(int(self.year) - 1)
                payslip_line_ids = self.env['hr.payslip.line'].search([
                    ('employee_id', '=', payslip_lines.employee_id.id),
                    ('slip_id.date_to', '>=', f"{ano_anterior}-12-01"),
                    ('slip_id.date_to', '<=', f"{ano_anterior}-12-31"),
                    ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
                ])
            else:
                # Si ES empleado variable, buscamos la grati de diciembre del año anterior
                ano_anterior = str(int(self.year) - 1)
                payslip_line_ids = self.env['hr.payslip.line'].search([
                    ('employee_id', '=', payslip_lines.employee_id.id),
                    ('slip_id.date_to', '>=', f"{ano_anterior}-12-01"),
                    ('slip_id.date_to', '<=', f"{ano_anterior}-12-31"),
                    ('salary_rule_id', '=', self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').id),
                ],limit=1)

            gratificacion_julio = sum(payslip_line_ids.mapped('total')) if payslip_line_ids else 0.0

            _logger.info(
                f"📌 [calcular_gratificacion****] Diciembre {self.year}: Grati Julio Usada: {gratificacion_julio} | Registros encontrados: {len(payslip_line_ids)}")
            _logger.debug(f"🔎 Registros encontrados en julio: {payslip_line_ids}")



            if not payslip_line_ids:
                _logger.warning(
                    f"⚠️ No se encontraron registros de gratificación en julio para el empleado {payslip_lines.employee_id.name} en el año {self.year}.")

            # 🔥 Asegurar que la gratificación se actualiza correctamente
            if payslip_lines.employee_id.categoria_kmc == 'empleado_variable' and gratificacion_julio:
                gratificacion = gratificacion_julio  # 🛠️ Sobrescribimos gratificación con el último valor válido

            _logger.info(f"✅ Gratificación FINAL para {payslip_lines.employee_id.name}: {gratificacion}")

            return max(gratificacion, gratificacion_julio)

        if month not in [7, 12]:
            _logger.info(f"🛑 No se proyecta gratificación en el mes {month}. Solo aplica en julio o diciembre.")
            return 0.0

        return gratificacion

    def remuneracion_variable(self, empleado):
        _logger.info(f"🔹 [INICIO] Remuneración Variable | Empleado: {empleado.name} | Año: {self.year}")

        if empleado.categoria_kmc == 'empleado_variable':
            _logger.info(f"✅ Empleado categorizado como 'empleado_variable'.")

            rem_variable_data = {}

            regla_gratificacion = self.env.ref('hr_payroll_community.hr_salary_rule_GRATPROP').name
            regla_bono_extraordinario = self.env.ref('hr_payroll_community.hr_salary_rule_GRATBONIF').name
            _logger.info(f"📌 Reglas excluidas: {regla_gratificacion}, {regla_bono_extraordinario}")

            rem_variable_tot_ids = self.env['renta.quinta.categoria'].search([
                ('empleado', '=', empleado.id),
                ('year', '=', self.year),
            ])
            _logger.info(f"📊 Registros totales en renta.quinta.categoria: {len(rem_variable_tot_ids)}")

            rem_variable_ids = rem_variable_tot_ids.filtered(
                lambda x: x.concepto != regla_gratificacion and
                          x.concepto != regla_bono_extraordinario and
                          x.concepto != 'Remuneración variable'
            )
            _logger.info(f"📊 Registros considerados para variable (excluidos gratif/bono): {len(rem_variable_ids)}")

            fecha_planilla_enero = '{0}-01-{1}'.format(
                self.year,
                int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla')),
            )
            fecha_planilla_enero = dateutil.parser.parse(fecha_planilla_enero).date()
            _logger.info(f"📅 Fecha base planilla enero: {fecha_planilla_enero}")

            proyectado = False
            monto = 0

            for x in range(0, 12):
                mes_nombre = MESES[x]
                fecha_mes = fecha_planilla_enero + relativedelta(months=x)

                dominio = [
                    ('employee_id', '=', empleado.id),
                    ('date_to', '=', fecha_mes),
                ]
                if x < 11:
                    dominio.append(('state', '=', 'done'))

                payslip_id = self.env['hr.payslip'].search(dominio)
                _logger.info(f"🔸 {mes_nombre.upper()} | Payslip encontrado: {bool(payslip_id)}")

                if payslip_id:
                    rem_variable_data[mes_nombre] = 0
                    _logger.info(f"   ➤ Asignado 0 (hay planilla en {mes_nombre})")
                else:
                    if not proyectado:
                        proyectado = True
                        _logger.info(
                            f"⚙️ Iniciando cálculo de promedio de últimos 3 meses para proyectar a {mes_nombre}...")

                        for y in range(0, 3):
                            if x - y >= 0:
                                mes_anterior = MESES[x - y]
                                valor_mes = sum(rem_variable_ids.mapped(mes_anterior))
                                monto += valor_mes
                                _logger.info(f"   🔹 {mes_anterior}: {valor_mes} sumado")
                            else:
                                mes_prev_anio = MESES[12 + x - y]
                                rem_variable_ano_pasado_tot_ids = self.env['renta.quinta.categoria'].search([
                                    ('empleado', '=', empleado.id),
                                    ('year', '=', int(self.year) - 1),
                                ])
                                rem_variable_ano_pasado_ids = rem_variable_ano_pasado_tot_ids.filtered(
                                    lambda x: x.concepto != regla_gratificacion and
                                              x.concepto != regla_bono_extraordinario and
                                              x.concepto != 'Remuneración variable'
                                )
                                valor_pasado = 0
                                if rem_variable_ano_pasado_ids:
                                    valor_pasado = sum(rem_variable_ano_pasado_ids.mapped(mes_prev_anio))
                                    monto += valor_pasado
                                _logger.info(f"   🔹 {mes_prev_anio} (año anterior): {valor_pasado} sumado")

                        monto = monto / 3.0 if monto else 0.0
                        _logger.info(f"📈 Promedio proyectado: {monto}")

                    rem_variable_data[mes_nombre] = monto
                    _logger.info(f"💾 Proyectado: {monto} asignado a {mes_nombre}")

                    rem_variable_ids.write({mes_nombre: 0})

            rem_variable_data.update({
                'empleado': empleado.id,
                'concepto': 'Remuneración variable',
                'year': self.year
            })

            _logger.info(f"📤 Datos a escribir (original): {rem_variable_data}")

            rem_variable_id = self.env['renta.quinta.categoria'].search([
                ('empleado', '=', empleado.id),
                ('year', '=', self.year),
                ('concepto', '=', 'Remuneración variable'),
            ])

            aplicar_flag = bool(getattr(empleado, 'apply_rem_variable_casuistica', False))

            en_seleccion = True
            if hasattr(self, 'employee_ids') and self.employee_ids:
                en_seleccion = empleado.id in self.employee_ids.ids

            if aplicar_flag and en_seleccion and not rem_variable_id:
                _logger.warning(
                    f"⚠️ Casuística activada: no existe línea de 'Remuneración variable' para {empleado.name}. "
                    f"Se recalculará para proyectar desde el mes ACTUAL usando el promedio de los 3 meses completos previos."
                )

                meses = list(MESES)
                mes_actual_num = fields.Date.context_today(self).month  # respeta TZ usuario

                meses_referencia = []
                monto_promedio = 0.0
                for y in range(3):
                    idx = mes_actual_num - 2 - y
                    if idx < 0:
                        break
                    mes_ref = meses[idx]
                    valor_mes = sum(rem_variable_ids.mapped(mes_ref))
                    monto_promedio += valor_mes
                    meses_referencia.append(mes_ref)
                    _logger.info(f"   🔹 {mes_ref}: {valor_mes} sumado para promedio")

                if meses_referencia:
                    monto_promedio = monto_promedio / len(meses_referencia)
                _logger.info(f"📈 Promedio base para proyección: {monto_promedio}")

                fin_planilla = int(self.env['ir.config_parameter'].sudo().get_param('fin_planilla'))
                base_enero = dateutil.parser.parse(f"{self.year}-01-{fin_planilla}").date()

                def _hay_payslip_en_mes(i_mes_1_based):
                    fecha_mes = base_enero + relativedelta(months=i_mes_1_based - 1)
                    dom = [('employee_id', '=', empleado.id), ('date_to', '=', fecha_mes)]
                    if i_mes_1_based < 12:
                        dom.append(('state', '=', 'done'))
                    return bool(self.env['hr.payslip'].search(dom, limit=1))

                proyeccion = {m: 0.0 for m in meses}
                for i, m in enumerate(meses, start=1):
                    if i < mes_actual_num:
                        proyeccion[m] = 0.0
                    else:
                        proyeccion[m] = 0.0 if _hay_payslip_en_mes(i) else monto_promedio

                for m in meses:
                    rem_variable_data[m] = proyeccion[m]

                _logger.info(f"📤 Datos a escribir (casuística aplicada): {rem_variable_data}")

            if rem_variable_id:
                rem_variable_id.write(rem_variable_data)
                _logger.info(f"✏️ Registro actualizado: ID={rem_variable_id.id}")
            else:
                nuevo = self.env['renta.quinta.categoria'].sudo().create(rem_variable_data)
                _logger.info(f"🆕 Registro creado: ID={nuevo.id}")

            _logger.info(f"✅ [FIN] Cálculo completo para {empleado.name}")

        else:
            _logger.warning(f"⛔ Empleado {empleado.name} no es 'empleado_variable'. Se omite.")

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)