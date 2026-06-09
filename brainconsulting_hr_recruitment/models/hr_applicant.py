# -*- coding:utf-8 -*-

from odoo import fields, models


class HrApplicant(models.Model):
    _inherit = 'hr.applicant'

    celular = fields.Char(string='Celular personal')
    email_personal = fields.Char(string='Email personal')
    identification_id = fields.Char(string='Nº identificación (DNI)')
    estado_civil = fields.Selection(selection=[
        ('soltero', 'SOLTERO'),
        ('casado', 'CASADO'),
    ], string='Estado Civil')
    estudios = fields.Char(string='Estudios')
    postgrado = fields.Char(string='Postgrado')
    tipo = fields.Selection(selection=[
        ('av', 'Av.'),
        ('jr', 'Jr.'),
        ('calle', 'Calle'),
        ('block', 'Block'),
        ('carretera', 'Carretera'),
        ('malecon', 'Malecón'),
        ('plaza', 'Plaza'),
        ('parque', 'Parque'),
        ('otros', 'Otros'),
    ], string='Tipo')
    direccion = fields.Char(string='Dirección.')
    tipo_num = fields.Selection(selection=[
        ('nro', 'Nro'),
        ('km', 'Km'),
        ('mz', 'Mz'),
        ('int', 'Int'),
        ('dpto', 'Dpto'),
        ('lote', 'Lote'),
        ('sector', 'Sector'),
        ('etapa', 'Etapa'),
    ], string='Tipo núm.')
    num = fields.Char(string='Núm.')
    country_id = fields.Many2one(
        comodel_name='res.country',
        string='País',
        default=lambda self: self.env['res.country'].search([('code', '=', 'PE')], limit=1).id,
    )
    departamento_id = fields.Many2one(
        comodel_name='res.country.state',
        string='Departamento',
    )
    provincia_id = fields.Many2one(
        comodel_name='res.city',
        string='Provincia',
    )
    distrito_id = fields.Many2one(
        comodel_name='l10n_pe.res.city.district',
        string='Distrito',
    )

    def create_employee_from_applicant(self):
        res = super(HrApplicant, self).create_employee_from_applicant()
        if 'context' in res:
            res['context'].update({
                'default_celular': self.celular,
                'default_email_personal': self.email_personal,
                'default_identification_id': self.identification_id,
                'default_estado_civil': self.estado_civil,
                'default_estudios': self.estudios,
                'default_postgrado': self.postgrado,
                'default_tipo': self.tipo,
                'default_direccion': self.direccion,
                'default_tipo_num': self.tipo_num,
                'default_num': self.num,
                'default_country_id': self.country_id.id,
                'default_departamento_id': self.departamento_id.id,
                'default_provincia_id': self.provincia_id.id,
                'default_distrito_id': self.distrito_id.id,
            })
        return res