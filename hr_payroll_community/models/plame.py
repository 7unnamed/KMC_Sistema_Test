# -*- coding: utf-8 -*-

from odoo import api, models, fields
from odoo.osv import expression


class Plame(models.Model):
    _name = "plame"
    _description = 'Plame'

    code = fields.Char(
        string='Código',
        size=4,
    )
    name = fields.Char(string='Descripción')
    active = fields.Boolean(
        string='Activo',
        default=True,
    )

    def name_get(self):
        result = []
        for record in self:
            name = '[{0}] {1}'.format(record.code, record.name)
            result.append((record.id, name))
        return result

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        args = args or []
        if operator == 'ilike' and not (name or '').strip():
            domain = []
        else:
            domain = ['|', ('name', operator, name), ('code', operator, name)]
        return self._search(expression.AND([domain, args]), limit=limit, access_rights_uid=name_get_uid)
