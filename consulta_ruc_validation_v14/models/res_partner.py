# -*- coding: utf-8 -*-
import logging
import requests
from odoo import models, fields, api
from odoo.exceptions import Warning

# Token de autenticación para la API de apis.net.pe
API_TOKEN = "apis-token-14050.NG0tFRTlJDZH1ExcjknPmkeFnAQvzNwB"
HEADERS = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Accept": "application/json"
}

# Función para obtener información de RUC
def get_ruc_info(numero_ruc):
    url = f"https://api.apis.net.pe/v2/sunat/ruc?numero={numero_ruc}"
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Error en la consulta de RUC: {e}")
        return None

# Función para obtener información de DNI
def get_dni_info(numero_dni):
    url = f"https://api.apis.net.pe/v2/reniec/dni?numero={numero_dni}"
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Error en la consulta de DNI: {e}")
        return None

# Función para obtener el tipo de cambio de un día específico
def get_exchange_rate(date):
    url = f"https://api.apis.net.pe/v2/sunat/tipo-cambio?date={date}"
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Error en la consulta del tipo de cambio: {e}")
        return None

# Función para verificar si una empresa es agente de retención
def check_agente_retencion(numero_ruc):
    url = f"https://api.apis.net.pe/v2/sunat/agente-retencion?numero={numero_ruc}"
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Error en la consulta de agente de retención: {e}")
        return None

class ResPartner(models.Model):
    _inherit = 'res.partner'

    state = fields.Selection([('habido', 'Habido'), ('nhabido', 'No Habido')], 'Estado')
    exchange_rate = fields.Float("Tipo de Cambio", digits=(12, 3))  # Nuevo campo para almacenar el tipo de cambio

    @api.model
    def create(self, vals):
        vals['name'] = "/"
        return super(ResPartner, self).create(vals)

    @api.onchange('vat','l10n_latam_identification_type_id')
    def onchange_vat(self):
        self.name = "/"


    def actualiza_ruc(self):
        for record in self:
            if record.l10n_latam_identification_type_id.id == 5:
                # Si es DNI
                if record.vat and len(record.vat) != 8:
                    raise Warning('El Dni debe tener 8 caracteres')
                else:
                    d = get_dni_info(record.vat)
                    if d:
                        record.name = d.get("nombreCompleto")

            elif record.l10n_latam_identification_type_id.id == 4:
                # Si es RUC
                if record.vat and len(record.vat) != 11:
                    raise Warning('El Ruc debe tener 11 caracteres')
                else:
                    ruc_data = get_ruc_info(record.vat)
                    if ruc_data:
                        record.name = ruc_data.get("razonSocial")
                        record.street = ruc_data.get("direccion")
                        record.is_company = True
                        record.active = ruc_data.get("estado", "").upper() == "ACTIVO"
                        record.state = "habido" if ruc_data.get("condicion", "").upper() == "HABIDO" else "nhabido"

            # Obtener tipo de cambio de hoy
            tipo_cambio_data = get_exchange_rate(fields.Date.today())
            if tipo_cambio_data:
                record.exchange_rate = tipo_cambio_data.get("venta", 0.0)

