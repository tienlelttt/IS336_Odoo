"""Mua/QC/sản xuất/giao/hóa đơn cho đủ 30 SKU bằng vai trò thật; rollback toàn bộ."""
import json
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
from odoo import Command,fields
from odoo.tools.float_utils import float_compare

assert env.cr.dbname=='baohan' or env.cr.dbname.startswith('bh_enterprise_stage_')
env=env(context={**env.context,'tracking_disable':True,'mail_create_nolog':True,
    'mail_notify_force_send':False,'mail_auto_subscribe_no_notify':True,'skip_sms':True})
users={k:env['res.users'].search([('login','=',k+'@baohan.local')]) for k in
       ('muahang','quandoc','qc','thukho','ketoan','kinhdoanh2','giamdoc')}
result={'database':env.cr.dbname,'receipts':[],'manufactured':[],'invoiced':[],'payments':[]}


def qc_release(insp,lot,qty):
    insp.write({'bh_lot_id':lot.id if lot else False,'qty':qty,'bh_accepted_qty':qty,'bh_rejected_qty':0,
                'bh_disposition_note':'Kiểm chứng R2: thao tác thử sẽ rollback'})
    for line in insp.inspection_lines:
        if line.question_type=='quantitative':
            assert line.uom_id==line.test_uom_id
            line.quantitative_value=(line.min_value+line.max_value)/2
        else:line.qualitative_value=line.test_line.ql_values.filtered('ok')[:1]
    insp.with_user(users['qc']).action_confirm()
    if insp.state=='waiting':insp.with_user(users['giamdoc']).action_approve()
    insp.with_user(users['qc']).action_bh_release()
    assert insp.bh_release_valid


def lot_for(p):
    life=p.expiration_time or 365
    return env['stock.lot'].create({'name':'VERIFY-R2-'+p.default_code,'product_id':p.id,
        'expiration_date':fields.Datetime.now()+timedelta(days=life),
        'removal_date':fields.Datetime.now()+timedelta(days=max(1,life-p.removal_time))})


def set_move(move,lot=None,qty=None):
    qty=move.product_uom_qty if qty is None else qty
    move.move_line_ids.unlink()
    location=move.location_id
    if location.usage=='internal':
        quant=env['stock.quant'].search([('product_id','=',move.product_id.id),('lot_id','=',lot.id if lot else False),
            ('location_id','child_of',location.id),('quantity','>',0)],order='quantity desc',limit=1)
        assert quant,(move.product_id.default_code,location.display_name)
        location=quant.location_id
    env['stock.move.line'].create({'move_id':move.id,'picking_id':move.picking_id.id,
        'product_id':move.product_id.id,'product_uom_id':move.product_uom.id,
        'location_id':location.id,'location_dest_id':move.location_dest_id.id,
        'lot_id':lot.id if lot else False,'quantity':qty})
    move.picked=True


def validate(pick):
    answer=pick.with_user(users['thukho']).button_validate()
    if isinstance(answer,dict) and answer.get('res_model')=='stock.backorder.confirmation':
        env[answer['res_model']].with_user(users['thukho']).with_context(answer['context']).create({}).process_cancel_backorder()
    assert pick.state=='done',(pick.name,answer,[(m.product_id.default_code,m.product_uom_qty,m.quantity,m.product_uom.name) for m in pick.move_ids])


class RollbackWorkflow(Exception):pass


try:
    with env.cr.savepoint():
        env['base.automation'].with_context(active_test=False).search([('action_server_ids.state','=','webhook')]).write({'active':False})
        products=env['product.product'].search([('default_code','=like','FG%')],order='default_code')
        assert len(products)==30
        needs=defaultdict(float)
        for p in products:
            bom=env['mrp.bom'].search([('product_tmpl_id','=',p.product_tmpl_id.id),('active','=',True)])
            assert len(bom)==1 and bom.bh_mass_balance_ok,p.default_code
            for line in bom.bom_line_ids:
                needs[line.product_id]+=line.product_qty*10/bom.product_qty
        grouped=defaultdict(list);raw_lots={}
        for p,qty in needs.items():
            supplier=p.seller_ids.filtered(lambda s:not s.purchase_requisition_line_id)[:1]
            assert supplier,p.default_code
            grouped[supplier.partner_id].append((p,max(qty*2+10,.1),supplier.price))
        for supplier,lines in grouped.items():
            po=env['purchase.order'].with_user(users['muahang']).create({'partner_id':supplier.id,
                'order_line':[Command.create({'product_id':p.id,'product_qty':q,'price_unit':price}) for p,q,price in lines]})
            po.with_user(users['muahang']).button_confirm()
            if po.state=='to approve':po.with_user(users['giamdoc']).button_approve()
            assert po.state=='purchase'
            for pick in po.picking_ids:
                for move in pick.move_ids:
                    p=move.product_id
                    lot=lot_for(p) if p.tracking!='none' else env['stock.lot']
                    raw_lots[p.id]=lot
                    set_move(move,lot)
                    if p.bh_qc_required:
                        insp=env['qc.inspection'].search([('bh_picking_id','=',pick.id),('product_id','=',p.id)])
                        assert len(insp)==1,(p.default_code,pick.name)
                        qc_release(insp,lot,move.product_uom_qty)
                validate(pick)
                result['receipts'].append(pick.name)
            bill=env['account.move'].with_user(users['ketoan']).create({'move_type':'in_invoice','partner_id':supplier.id,
                'invoice_date':fields.Date.today(),'invoice_line_ids':[Command.create({'product_id':l.product_id.id,
                    'purchase_line_id':l.id,'quantity':l.qty_received,'price_unit':l.price_unit,
                    'product_uom_id':l.product_uom_id.id}) for l in po.order_line]})
            bill.with_user(users['ketoan']).action_post()
        customer=env['res.partner'].search([('ref','=','KH10')])
        invoices=env['account.move']
        for p in products:
            so=env['sale.order'].with_user(users['kinhdoanh2']).create({'partner_id':customer.id,
                'order_line':[Command.create({'product_id':p.id,'product_uom_qty':10,'product_uom_id':p.uom_id.id,'price_unit':p.list_price})]})
            if so.bh_credit_risk_reasons():
                so.bh_credit_approval_reason='Kiểm chứng rollback R2'
                so.with_user(users['giamdoc']).action_bh_approve_credit()
            so.with_user(users['kinhdoanh2']).action_confirm()
            bom=env['mrp.bom'].search([('product_tmpl_id','=',p.product_tmpl_id.id),('active','=',True)])
            mo=env['mrp.production'].search([('origin','=',so.name),('product_id','=',p.id),('state','not in',['done','cancel'])])
            if not mo:
                mo=env['mrp.production'].with_user(users['quandoc']).create({'product_id':p.id,'product_qty':10,
                    'product_uom_id':p.uom_id.id,'bom_id':bom.id,'origin':so.name})
            if mo.state=='draft':mo.with_user(users['quandoc']).action_confirm()
            for pick in mo.picking_ids.filtered(lambda x:x.state not in ('done','cancel')):
                for move in pick.move_ids:set_move(move,raw_lots[move.product_id.id])
                validate(pick)
            mo.with_user(users['quandoc']).action_assign();mo.qty_producing=10
            finished_lot=lot_for(p);mo.lot_producing_ids=finished_lot
            for move in mo.move_raw_ids:set_move(move,raw_lots[move.product_id.id])
            for move in mo.move_byproduct_ids:
                move.quantity=move.product_uom_qty;move.picked=True
            insp=env['qc.inspection'].search([('bh_production_id','=',mo.id)])
            assert len(insp)==1
            if p.bh_qc_temperature_mode=='cold':assert 'lạnh' in insp.test.name
            if p.bh_qc_temperature_mode=='frozen':assert 'cấp đông' in insp.test.name
            qc_release(insp,finished_lot,10)
            answer=mo.with_user(users['quandoc']).with_context(skip_consumption=True).button_mark_done()
            assert mo.state=='done',(p.default_code,answer)
            result['manufactured'].append(p.default_code)
            for pick in so.picking_ids.filtered(lambda x:x.state not in ('done','cancel')):
                for move in pick.move_ids:set_move(move,finished_lot)
                validate(pick)
            inv=so.with_user(users['ketoan'])._create_invoices();inv.invoice_date=fields.Date.today()
            inv.with_user(users['ketoan']).action_post();invoices|=inv
            result['invoiced'].append(p.default_code)
            print('WORKFLOW_R2_OK='+p.default_code,flush=True)
        journal=env['account.journal'].search([('type','=','cash')],limit=1)
        for invoice,ratio in ((invoices[:1],1),(invoices[-1:],.5)):
            amount=invoice.amount_total*ratio
            env['account.payment.register'].with_user(users['ketoan']).with_context(active_model='account.move',active_ids=invoice.ids).create({
                'journal_id':journal.id,'payment_date':fields.Date.today(),'amount':amount})._create_payments()
            assert abs(invoice.amount_residual-invoice.amount_total*(1-ratio))<=1
            result['payments'].append({'ratio':ratio,'residual':invoice.amount_residual})
        negative=env['stock.quant'].search([('quantity','<',0),('location_id.usage','=','internal')]).filtered(
            lambda q:float_compare(q.quantity,0,precision_rounding=q.product_id.uom_id.rounding)<0)
        assert not negative,[(q.product_id.default_code,q.quantity,q.location_id.display_name) for q in negative]
        result['passed_skus']=len(result['manufactured'])
        raise RollbackWorkflow()
except RollbackWorkflow:pass
finally:
    env.cr.rollback();result['rolled_back']=True
    Path('/tmp/business-workflow-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('BUSINESS_WORKFLOW_SUMMARY='+json.dumps({'passed_skus':result.get('passed_skus',0),'receipts':len(result['receipts']),
    'invoiced_skus':len(result['invoiced']),'payments':len(result['payments']),'rolled_back':True}),flush=True)
