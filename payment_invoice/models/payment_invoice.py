from ast import Store
from odoo import api, models, fields
from odoo.exceptions import ValidationError, UserError
   
class AccountPayment(models.Model):
    _inherit = "account.payment"

    factura_proveedor =fields.Many2many('account.move', 'account_invoice_payment_rel', 'payment_id', 'invoice_id', string="Invoices", copy=False)
 


