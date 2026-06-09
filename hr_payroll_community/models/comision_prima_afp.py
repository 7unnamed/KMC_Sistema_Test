# -*- coding: utf-8 -*-

from odoo import api, models, fields


class ComisionPrimaAFP(models.Model):
    _name = "comision.prima.afp"

    def _default_ano(self):
        ano_actual = fields.Datetime.now().year
        ano_id = self.env['ano'].search([
            ('name', '=', str(ano_actual))
        ])
        if not ano_id:
            for x in range(-1, 2):
                ano = str(ano_actual + x)
                nuevo_ano_id = self.env['ano'].search([
                    ('name', '=', ano)
                ])
                if not nuevo_ano_id:
                    nuevo_ano_id = self.env['ano'].create({
                        'name': ano,
                    })
                    if not ano_id and ano_actual == int(ano):
                        ano_id = nuevo_ano_id
        return ano_id

    ano = fields.Many2one(
        comodel_name='ano',
        string='Año',
        default=_default_ano,
    )
    mes = fields.Selection(selection=[
        ('01', 'Enero'),
        ('02', 'Febrero'),
        ('03', 'Marzo'),
        ('04', 'Abril'),
        ('05', 'Mayo'),
        ('06', 'Junio'),
        ('07', 'Julio'),
        ('08', 'Agosto'),
        ('09', 'Septiembre'),
        ('10', 'Octubre'),
        ('11', 'Noviembre'),
        ('12', 'Diciembre'),
    ], string='Mes')
    line_ids = fields.One2many(
        comodel_name='comision.prima.afp.line',
        inverse_name='comision_prima_afp_id',
        string='Comisión y Prima',
    )

    def crear_data_comision(self):
        self._default_ano()
        ano_2023_id = self.env['ano'].search([
            ('name', '=', '2023')
        ])
        if not ano_2023_id:
            ano_2023_id = self.env['ano'].create({
                'name': '2023',
            })
        comision_prima_afp_202301_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '01'),
        ])
        if not comision_prima_afp_202301_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '01',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.79,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                ],
            })
        comision_prima_afp_202302_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '02'),
        ])
        if not comision_prima_afp_202302_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '02',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.79,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                ],
            })
        comision_prima_afp_202303_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '03'),
        ])
        if not comision_prima_afp_202303_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '03',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.79,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11426.35,
                    }),
                ],
            })
        comision_prima_afp_202304_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '04'),
        ])
        if not comision_prima_afp_202304_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '04',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.79,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                ],
            })
        comision_prima_afp_202305_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '05'),
        ])
        if not comision_prima_afp_202305_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '05',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.79,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                ],
            })
        comision_prima_afp_202306_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '06'),
        ])
        if not comision_prima_afp_202306_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '06',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.78,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11629.68,
                    }),
                ],
            })
        comision_prima_afp_202307_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '07'),
        ])
        if not comision_prima_afp_202307_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '07',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.78,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                ],
            })
        comision_prima_afp_202308_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '08'),
        ])
        if not comision_prima_afp_202308_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '08',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.78,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                ],
            })
        comision_prima_afp_202309_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '09'),
        ])
        if not comision_prima_afp_202309_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '09',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.78,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11713.96,
                    }),
                ],
            })
        comision_prima_afp_202310_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '10'),
        ])
        if not comision_prima_afp_202310_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '10',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.78,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                ],
            })
        comision_prima_afp_202311_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '11'),
        ])
        if not comision_prima_afp_202311_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '11',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.78,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                ],
            })
        comision_prima_afp_202312_id = self.with_context(active_test=False).search([
            ('ano', '=', ano_2023_id.id),
            ('mes', '=', '12'),
        ])
        if not comision_prima_afp_202312_id:
            self.create({
                'ano': ano_2023_id.id,
                'mes': '12',
                'line_ids': [
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.HABITAT_afp').id,
                        'comision_flujo': 1.47,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.INTEGRA_afp').id,
                        'comision_flujo': 1.55,
                        'comision_saldo': 0.78,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PRIMA_afp').id,
                        'comision_flujo': 1.60,
                        'comision_saldo': 1.25,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                    (0, 0, {
                        'afp_id': self.env.ref('hr_payroll_community.PROFUTURO_afp').id,
                        'comision_flujo': 1.69,
                        'comision_saldo': 1.20,
                        'prima_seguro': 1.84,
                        'aporte_obligatorio': 10,
                        'remu_max_asegurable': 11805.62,
                    }),
                ],
            })


class ComisionPrimaAFPLine(models.Model):
    _name = "comision.prima.afp.line"

    comision_prima_afp_id = fields.Many2one(
        comodel_name='comision.prima.afp',
        string='Comisión y Prima AFP',
    )
    afp_id = fields.Many2one(
        comodel_name='afp',
        string='AFP',
    )
    comision_flujo = fields.Float(string='Comisión sobre flujo (%)')
    comision_saldo = fields.Float(string='Comisión sobre saldo (%)')
    prima_seguro = fields.Float(string='Prima de Seguros (%)')
    aporte_obligatorio = fields.Float(string='Aporte Obligatorio (%)')
    remu_max_asegurable = fields.Float(string='Remuneración Máxima Asegurable (S/.)')
