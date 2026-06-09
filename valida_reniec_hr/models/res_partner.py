# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, api
from odoo.exceptions import Warning

import requests


def get_data_doc_number(tipo_doc, numero_doc):
    url = 'https://apiperu.dev/api'
    raw = '%s/%s/%s' % (url, tipo_doc, str(numero_doc))
    res = {'error': True, 'message': None, 'data': {}}
    headers = {'Authorization': 'Bearer 4bcdbcfce58a5fe1e9cf548749ba6c9f10b496d9e4880edbe60db7472cfe014d',
               'Content-Type': 'application/json'}

    try:
        response = requests.get(url=raw, headers=headers)

    except requests.exceptions.ConnectionError as e:
        res['message'] = 'Error en la conexion'
        return res

    if response.status_code == 200:
        res['error'] = False
        res['data'] = response.json()
    else:
        try:
            res['message'] = response.json()['detail']
        except Exception as e:
            res['error'] = response
    return res


class ResPartner(models.Model):
    _inherit = 'hr.employee'

    #@api.onchange('identification_id')
    #def vat_change(self):
    #    self.actualiza_dni()

    def actualiza_dni(self):
        for record in self:
                if record.identification_id and len(record.identification_id) != 8:
                    raise Warning('El Dni o C.E debe tener 8 caracteres')
                else:
                    d = get_data_doc_number('dni', record.identification_id)
                    if not d['error']:
                        d = d['data']
                        r = d['data']
                        record.name = r['nombre_completo']
