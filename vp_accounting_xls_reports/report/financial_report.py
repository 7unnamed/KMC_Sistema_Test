# -*- encoding: utf-8 -*-

from odoo import models, api, fields, _
from odoo.exceptions import UserError


class PLBSReportXls(models.AbstractModel):
    _name = 'report.vp.accounting.xls'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, lines):
        sheet = workbook.add_worksheet("Balance Sheet")

        sheet.set_column('B:B', 50)
        sheet.set_column('C:C', 20)
        sheet.set_column('D:D', 20)

        format1 = workbook.add_format({'font_size': 14, 'bottom': True, 'right': True, 'left': True, 'top': True, 'align': 'center', 'bold': True})
        format11 = workbook.add_format({'font_size': 12, 'align': 'center', 'right': True, 'left': True, 'bottom': True, 'top': True, 'bold': True})
        format112 = workbook.add_format({'font_size': 10, 'align': 'left', 'right': True, 'left': True, 'bottom': True, 'top': True, 'bold': True})
        format32 = workbook.add_format({'font_size': 10, 'align': 'left', 'right': True, 'left': True, 'bottom': True, 'top': True})

        if not data.get('form') or not self.env.context.get('active_model') or not self.env.context.get('active_id'):
            raise UserError(_("Form content is missing, this report cannot be printed."))

        print (self, self.env.context.get('active_model'), 'MMMMMMMMMM\n\n\n\n\n')
        #self.model = self.env.context.get('active_model')
        account_res = self.env['report.accounting_pdf_reports.report_financial'].with_context(data['form'].get('used_context',{})).get_account_lines(data.get('form'))

        if data['form']['account_report_id'][0] == 4:
            sheet.merge_range('B1:D1', 'Balance Sheet', format1)
        elif data['form']['account_report_id'][0] == 1:
            sheet.merge_range('B1:D1', 'Profit and Loss', format1)

        data=data['form']
        sheet.write(4, 1, 'Target Moves', format11)
        if data['target_move'] == 'all':
            sheet.write(4, 2, 'All Entries', format112)
        elif data['target_move'] == 'posted':
            sheet.write(4, 2, 'All Posted Entries', format112)
        if data['date_from']:
            sheet.write(4, 4, 'Date from', format11)
            sheet.write(4, 5, data['date_from'], format112)
        if data['date_to']:
            sheet.write(5, 4, 'Date to', format11)
            sheet.write(5, 5, data['date_to'], format112)
        
        sheet.write(8, 1, 'name', format112)
        if data['debit_credit'] == 1:
            sheet.write(8, 4, 'Debit', format112)
            sheet.write(8, 5, 'Credit', format112)
        sheet.write(8, 2, 'Balance', format112)

        if 'label_filter' in data and data['label_filter']:
            sheet.write(8, 3, data['label_filter'], format112)

        w_row_no = 9
        symbol = self.env.user.company_id.currency_id.symbol
        for acc in account_res:
            format_right = False
            format_main = format112
            if acc['level'] == 1:
                format_main = format112
                format_right = workbook.add_format(
                    {'font_size': 10, 'align': 'right', 'right': True, 'left': True, 'bottom': True, 'top': True, 'bold': True})
            if int(acc['level']) in [0, 2]:
                format_right = workbook.add_format(
                    {'font_size': 10, 'align': 'right', 'right': True, 'left': True, 'bottom': True, 'top': True, 'bold': True})
            elif acc['level'] == 4:
                format_main = format32
                format_right = workbook.add_format(
                    {'font_size': 10, 'align': 'right', 'right': True, 'left': True, 'bottom': True, 'top': True})
            if acc['level'] != 0:
                print (acc, 'LEVEL123')
                sheet.write(w_row_no, 1, int(acc['level'])*' '+ acc['name'], format_main)

                if data['debit_credit'] == 1:
                    sheet.write(w_row_no, 1, symbol+""+str(acc['debit']), format_right)
                    sheet.write(w_row_no, 2, symbol+""+str(acc['credit']), format_right)
                sheet.write(w_row_no, 2, symbol+""+str(acc['balance']), format_right)
                if 'label_filter' in data and 'balance_cmp' in acc:
                    sheet.write(w_row_no, 3, symbol+""+str(acc['balance_cmp']), format_right)
                w_row_no += 1   

