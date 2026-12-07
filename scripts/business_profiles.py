"""Thông số và công thức giả lập có kiểm tra khối lượng; không phải công thức được doanh nghiệp cung cấp."""


def apply_business_profiles(d):
    d['DATASET_VERSION']='enterprise_20261206_v2'
    d['RECIPE_REVISION']='2026-12-R2'
    d['RAW'] += [
        ('RM41','Nước tinh khiết dùng sản xuất','NVL khô','L',800,365,'NCC17',100,400),
        ('RM42','Gelatin bột thực phẩm','NVL khô','kg',280000,730,'NCC10',1,5),
        ('RM43','Phô mai mascarpone','NVL mát','kg',210000,60,'NCC11',5,20),
        ('RM44','Bánh sâm panh dùng tiramisu','NVL khô','kg',90000,180,'NCC10',5,20),
        ('RM45','Bột lúa mạch đen','NVL khô','kg',35000,180,'NCC16',20,80),
    ]
    d['WORKCENTERS'].append(('WC06','Phòng lạnh định hình',80000,1))
    # Khối lượng thực phẩm sử dụng trên một đơn vị tồn kho; L dùng mật độ giả định có ghi nguồn.
    d['RAW_NET_KG']={r[0]:(1 if r[3]=='kg' else .05 if r[0]=='RM08' else
                         {'RM09':1.03,'RM14':.92,'RM38':1.05}.get(r[0],1)) for r in d['RAW'] if r[0].startswith('RM')}
    d['PACK_WEIGHT_KG']={'PK01':.003,'PK02':.020,'PK03':.015,'PK04':.006,'PK05':.250,
        'PK06':.006,'PK07':.005,'PK08':.002,'PK09':.020,'PK10':.020,'PK11':.025,
        'PK12':.0005,'PK13':.005,'PK14':.0015,'PK15':.005}
    # Quy cách: số bánh trong một đơn vị bán, g/bánh, m3/gói, nhóm quy trình, bao bì/gói.
    profiles={
        'FG01':(6,60,.0030,'bread',{'PK01':1,'PK05':.05}),
        'FG02':(1,400,.003744,'bread',{'PK01':1,'PK05':.05}),
        'FG03':(1,400,.003744,'rye',{'PK01':1,'PK05':.05}),
        'FG04':(1,400,.003744,'wholemeal',{'PK01':1,'PK05':.05}),
        'FG05':(10,40,.0025,'sponge',{'PK02':1,'PK05':.05}),
        'FG06':(20,20,.0030,'tea_cake',{'PK03':1,'PK05':.06}),
        'FG07':(6,75,.0027,'mousse',{'PK11':1,'PK12':1}),
        'FG08':(1,250,.0015,'cookie_choc',{'PK04':1,'PK05':.05}),
        'FG09':(5,100,.0035,'pizza_base',{'PK06':1,'PK05':.04}),
        'FG10':(3,250,.0060,'pizza_base',{'PK06':1,'PK05':.06}),
        'FG11':(1,250,.0025,'pizza',{'PK06':1,'PK05':.05}),
        'FG12':(24,15,.0040,'tart_shell',{'PK03':1,'PK05':.06}),
        'FG13':(1,70,.0008,'laminated',{'PK07':1,'PK12':1}),
        'FG14':(1,90,.0009,'danish',{'PK07':1,'PK12':1}),
        'FG15':(1,90,.0009,'cinnamon',{'PK07':1,'PK12':1}),
        'FG16':(1,100,.0010,'cheese_bread',{'PK01':1,'PK12':1}),
        'FG17':(1,100,.0010,'pork_bread',{'PK01':1,'PK12':1}),
        'FG18':(1,110,.0011,'sausage_bread',{'PK01':1,'PK12':1}),
        'FG19':(1,250,.0018,'orange_sponge',{'PK02':1,'PK12':1}),
        'FG20':(1,250,.0018,'choc_sponge',{'PK02':1,'PK12':1}),
        'FG21':(1,90,.0006,'berry_muffin',{'PK08':1,'PK12':1}),
        'FG22':(1,90,.0006,'choc_muffin',{'PK08':1,'PK12':1}),
        'FG23':(6,50,.0020,'brownie',{'PK09':1,'PK12':1}),
        'FG24':(1,200,.0015,'almond_cookie',{'PK10':1,'PK12':1}),
        'FG25':(1,200,.0015,'oat_cookie',{'PK10':1,'PK12':1}),
        'FG26':(6,45,.0027,'egg_tart',{'PK14':6,'PK11':1,'PK12':1}),
        'FG27':(6,70,.0027,'cheesecake',{'PK11':1,'PK12':1}),
        'FG28':(6,70,.0027,'tiramisu',{'PK11':1,'PK12':1}),
        'FG29':(24,15,.0040,'tart_shell',{'PK03':1,'PK13':1,'PK12':1}),
        'FG30':(6,60,.0030,'burger',{'PK15':1,'PK12':1}),
    }
    bread={'RM01':.62,'RM41':.36,'RM09':.06,'RM03':.045,'RM04':.012,'RM05':.008,'RM07':.035,'RM08':.5}
    laminated={'RM01':.60,'RM41':.30,'RM09':.05,'RM03':.06,'RM04':.012,'RM05':.01,'RM07':.24,'RM08':.5,'RM18':.01}
    sponge={'RM02':.28,'RM03':.25,'RM08':7,'RM09':.12,'RM14':.10,'RM06':.004,'RM27':.003}
    muffin={'RM02':.32,'RM03':.20,'RM08':4,'RM09':.16,'RM14':.10,'RM06':.008,'RM07':.09,'RM27':.003}
    cookie={'RM02':.45,'RM07':.25,'RM03':.24,'RM08':2,'RM06':.004,'RM04':.003,'RM27':.003}
    tart={'RM02':.65,'RM07':.32,'RM03':.16,'RM08':2.5,'RM04':.003,'RM27':.003}

    def mix(base,scale=1,extra=None):
        result={k:v*scale for k,v in base.items()}
        for k,v in (extra or {}).items():result[k]=result.get(k,0)+v
        return result

    recipes={
        'bread':bread,
        'rye':{'RM01':.38,'RM45':.18,'RM17':.08,'RM41':.48,'RM03':.035,'RM04':.012,'RM05':.009,'RM14':.025,'RM16':.008},
        'wholemeal':{'RM01':.32,'RM17':.32,'RM41':.49,'RM09':.035,'RM03':.04,'RM04':.012,'RM05':.009,'RM14':.03},
        'sponge':sponge,'tea_cake':mix(sponge,.9,{'RM07':.12,'RM10':.06}),
        'pizza_base':{'RM01':.65,'RM41':.42,'RM14':.035,'RM04':.014,'RM05':.009,'RM03':.015},
        'pizza':{'RM01':.38,'RM41':.22,'RM14':.025,'RM04':.008,'RM05':.006,'RM13':.13,'RM11':.20,'RM12':.20},
        'tart_shell':tart,'laminated':laminated,
        'danish':mix(laminated,.85,{'RM23':.08,'RM29':.03,'RM32':.02}),
        'cinnamon':mix(bread,.9,{'RM26':.006,'RM22':.05,'RM03':.03}),
        'cheese_bread':mix(bread,.9,{'RM11':.08,'RM30':.015}),
        'pork_bread':mix(bread,.9,{'RM33':.08,'RM34':.02}),
        'sausage_bread':mix(bread,.85,{'RM12':.14,'RM34':.03,'RM39':.005}),
        'orange_sponge':mix(sponge,1,{'RM38':.04}),
        'choc_sponge':mix(sponge,.95,{'RM21':.06,'RM16':.025}),
        'berry_muffin':mix(muffin,1,{'RM24':.12,'RM28':.015}),
        'choc_muffin':mix(muffin,1,{'RM15':.07,'RM21':.05}),
        'brownie':{'RM02':.25,'RM07':.18,'RM03':.20,'RM08':4,'RM21':.18,'RM16':.02,'RM19':.06,'RM06':.003,'RM04':.003,'RM27':.003},
        'cookie_choc':mix(cookie,1,{'RM15':.10}),
        'almond_cookie':mix(cookie,.95,{'RM18':.10,'RM35':.025}),
        'oat_cookie':mix(cookie,.85,{'RM20':.18,'RM23':.06}),
        'egg_tart':mix(tart,.5,{'RM08':5,'RM09':.15,'RM03':.06,'RM32':.04,'RM29':.03,'RM10':.03}),
        'cheesecake':{'RM02':.16,'RM07':.16,'RM03':.16,'RM08':4,'RM31':.32,'RM10':.08,'RM36':.015,'RM42':.008,'RM41':.04},
        'mousse':{'RM02':.06,'RM08':1,'RM03':.12,'RM10':.46,'RM09':.08,'RM42':.01,'RM41':.06,'RM25':.21,'RM16':.01},
        'tiramisu':{'RM44':.24,'RM43':.40,'RM10':.16,'RM03':.11,'RM37':.015,'RM16':.02,'RM41':.09,'RM42':.008},
        'burger':mix(bread,1,{'RM39':.012,'RM40':.002}),
    }
    old_batches={c:q for c,q,*_ in d['BOMS']}
    new_boms=[];d['PRODUCT_PROFILES']={};d['RECIPE_LOSS_LIMITS']={}
    for code,(pieces,grams,volume,family,pack) in profiles.items():
        net=pieces*grams/1000;batch=old_batches[code];mass=net*batch
        components=[(c,round(q*mass,6)) for c,q in recipes[family].items()]
        components += [(c,round(q*batch,6)) for c,q in pack.items()]
        byproduct=round(mass*(.005 if family in ('mousse','cheesecake','tiramisu') else .01),6)
        operations=[('Cân và chuẩn bị nguyên liệu','WC01',25)]
        if family in ('laminated','danish'):
            operations += [('Cán gấp bơ và nghỉ lạnh','WC01',90),('Ủ tạo nở','WC02',100)]
        elif family in ('bread','rye','wholemeal','cinnamon','cheese_bread','pork_bread','sausage_bread','burger','pizza_base','pizza'):
            operations += [('Nhào, tạo hình và ủ','WC02',90)]
        if family!='tiramisu':operations += [('Nướng / nướng phần đế','WC03',35)]
        if family in ('mousse','cheesecake','tiramisu','egg_tart'):
            operations += [('Phối trộn / hoàn thiện phần kem','WC01',25),('Làm lạnh định hình','WC06',240)]
        operations += [('Kiểm quy cách và đóng gói','WC04',35)]
        if code in ('FG09','FG10','FG11','FG12','FG29'):operations += [('Cấp đông','WC05',90)]
        new_boms.append((code,batch,components,operations,byproduct))
        packmass=sum(d['PACK_WEIGHT_KG'][c]*q for c,q in pack.items())
        cold=family in ('mousse','cheesecake','tiramisu','egg_tart')
        d['PRODUCT_PROFILES'][code]={'net_kg':net,'gross_kg':round(net+packmass,6),'volume':volume,
            'pieces':pieces,'piece_grams':grams,'family':family,
            'qc':'frozen' if code in ('FG09','FG10','FG11','FG12','FG29') else 'cold' if cold else 'baked',
            'note':f'Quy cách tồn kho: {pieces} bánh × {grams} g/bánh; khối lượng tịnh {net:g} kg.'}
        d['RECIPE_LOSS_LIMITS'][code]=(0,15) if family in ('mousse','tiramisu') else (3,30)
    d['BOMS']=new_boms
