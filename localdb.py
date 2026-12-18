"""SQLite persistence adapter for MovieMagic's local development mode."""
import json, os, re, sqlite3
from decimal import Decimal
from contextlib import contextmanager
from boto3.dynamodb.types import TypeDeserializer
from botocore.exceptions import ClientError

_configured_db_path = os.environ.get("MOVIEMAGIC_DB_PATH", "moviemagic.db")
DB_PATH = (
    _configured_db_path
    if os.path.isabs(_configured_db_path)
    else os.path.join(os.path.dirname(__file__), _configured_db_path)
)
KEYS = {'MovieMagic_Users':'email','MovieMagic_Movies':'movie_id','MovieMagic_Shows':'show_id','MovieMagic_Bookings':'booking_id'}
_DES = TypeDeserializer()

def _err(code, msg):
    return ClientError({'Error': {'Code': code, 'Message': msg}}, 'SQLiteAdapter')
def _clean(v):
    if isinstance(v, Decimal): return int(v) if v % 1 == 0 else float(v)
    if isinstance(v, dict): return {k:_clean(x) for k,x in v.items()}
    if isinstance(v, list): return [_clean(x) for x in v]
    return v

def _decode(v):
    if isinstance(v, dict) and len(v)==1 and next(iter(v)) in {'S','N','BOOL','NULL','M','L','SS','NS'}:
        return _clean(_DES.deserialize(v))
    if isinstance(v, dict): return {k:_decode(x) for k,x in v.items()}
    if isinstance(v, list): return [_decode(x) for x in v]
    return v

class LocalDB:
    def __init__(self): self.init()
    def connect(self):
        os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
        c = sqlite3.connect(DB_PATH, timeout=20)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        c.execute("PRAGMA busy_timeout = 20000")
        return c
    def init(self):
        with self.connect() as c:
            for t,k in KEYS.items(): c.execute(f'CREATE TABLE IF NOT EXISTS "{t}" (pk TEXT PRIMARY KEY, data TEXT NOT NULL)')
    def Table(self,name): return LocalTable(self,name)

class LocalTable:
    def __init__(self,db,name): self.db=db; self.name=name; self.key=KEYS[name]
    def get_item(self,Key,**kw):
        with self.db.connect() as c: r=c.execute(f'SELECT data FROM "{self.name}" WHERE pk=?',(str(Key[self.key]),)).fetchone()
        return {'Item':json.loads(r['data'])} if r else {}
    def put_item(self,Item,ConditionExpression=None,**kw):
        key=str(Item[self.key])
        with self.db.connect() as c:
            old=c.execute(f'SELECT 1 FROM "{self.name}" WHERE pk=?',(key,)).fetchone()
            if ConditionExpression and old: raise _err('ConditionalCheckFailedException','Item already exists')
            c.execute(f'INSERT INTO "{self.name}"(pk,data) VALUES(?,?) ON CONFLICT(pk) DO UPDATE SET data=excluded.data',(key,json.dumps(Item,default=str)))
        return {'ResponseMetadata':{'HTTPStatusCode':200}}
    def scan(self,**kw):
        with self.db.connect() as c: rows=c.execute(f'SELECT data FROM "{self.name}"').fetchall()
        return {'Items':[json.loads(x['data']) for x in rows]}
    def query(self,**kw):
        expr=kw.get('KeyConditionExpression'); field=None; val=None
        if expr is not None and hasattr(expr, '_values') and len(expr._values)==2:
            field=getattr(expr._values[0], 'name', None); val=expr._values[1]
        rows=self.scan()['Items']
        if field: rows=[x for x in rows if x.get(field)==val]
        if kw.get('ScanIndexForward') is False: rows.reverse()
        return {'Items':rows}
    def update_item(self,Key,UpdateExpression,ExpressionAttributeValues=None,**kw):
        vals=ExpressionAttributeValues or {}; names=kw.get('ExpressionAttributeNames',{})
        with self.db.connect() as c:
            r=c.execute(f'SELECT data FROM "{self.name}" WHERE pk=?',(str(Key[self.key]),)).fetchone()
            if not r: raise _err('ResourceNotFoundException','Item not found')
            item=json.loads(r['data']); _apply_update(item,UpdateExpression,vals,names)
            c.execute(f'UPDATE "{self.name}" SET data=? WHERE pk=?',(json.dumps(item,default=str),str(Key[self.key])))
        return {'Attributes':item}

def _apply_update(item, expr, vals, names):
    # Supports the SET/REMOVE operations used by the app.
    setpart, _, removepart = expr.partition(' REMOVE ')
    setpart = setpart.removeprefix('SET ').strip()
    for clause in re.split(r',\s*(?![^{}]*\})', setpart):
        if not clause.strip(): continue
        m=re.match(r'(.+?)\s*=\s*(.+)$',clause.strip())
        if not m: continue
        path=m.group(1).strip(); value=m.group(2).strip()
        for alias,real in names.items(): path=path.replace(alias,real)
        if value in vals: v=vals[value]
        else:
            sub=re.match(r'([\w.]+)\s*([+-])\s*(:\w+)',value)
            if sub:
                field,op,token=sub.groups(); v=item.get(field,0)+(1 if op=='+' else -1)*vals[token]
            else: continue
        if '.' in path:
            parent,child=path.split('.',1); item.setdefault(parent,{})[child]=v
        else: item[path]=v
    if removepart:
        for path in removepart.split(','):
            path=path.strip()
            for alias,real in names.items(): path=path.replace(alias,real)
            if '.' in path:
                p,ch=path.split('.',1); item.get(p,{}).pop(ch,None)
            else: item.pop(path,None)

def transact_write_items(TransactItems):
    db=LocalDB()
    with db.connect() as c:
        try:
            c.execute('BEGIN IMMEDIATE')
            for op in TransactItems:
                if 'Put' in op:
                    p=op['Put']; table=p['TableName']; item={k:_decode(v) for k,v in p['Item'].items()}; key=str(item[KEYS[table]])
                    if c.execute(f'SELECT 1 FROM "{table}" WHERE pk=?',(key,)).fetchone(): raise _err('TransactionCanceledException','Duplicate booking')
                    c.execute(f'INSERT INTO "{table}"(pk,data) VALUES(?,?)',(key,json.dumps(item,default=str)))
                elif 'Update' in op:
                    p=op['Update']; table=p['TableName']; keyobj={k:_decode(v) for k,v in p['Key'].items()}; key=str(keyobj[KEYS[table]])
                    row=c.execute(f'SELECT data FROM "{table}" WHERE pk=?',(key,)).fetchone()
                    if not row: raise _err('TransactionCanceledException','Item not found')
                    item=json.loads(row['data']); names=p.get('ExpressionAttributeNames',{}); vals={k:_decode(v) for k,v in p.get('ExpressionAttributeValues',{}).items()}; cond=p.get('ConditionExpression','')
                    if not _condition(item,cond,vals,names): raise _err('TransactionCanceledException','Condition failed')
                    _apply_update(item,p['UpdateExpression'],vals,names)
                    c.execute(f'UPDATE "{table}" SET data=? WHERE pk=?',(json.dumps(item,default=str),key))
            c.commit()
        except Exception:
            c.rollback(); raise

def _condition(item,expr,vals,names):
    if not expr: return True
    parts=re.split(r'\s+AND\s+',expr)
    for part in parts:
        part=part.strip()
        for a,b in names.items(): part=part.replace(a,b)
        m=re.match(r'attribute_not_exists\(([^)]+)\)',part)
        if m:
            path=m.group(1); parent, dot, child=path.partition('.')
            if (item.get(parent,{}).get(child) if dot and isinstance(item.get(parent),dict) else item.get(path)) is not None: return False
            continue
        m=re.match(r'([\w.]+)\s*(>=|=)\s*(:\w+)',part)
        if m:
            field,op,tok=m.groups(); actual=item
            for p in field.split('.'): actual=actual.get(p) if isinstance(actual,dict) else None
            if op=='=' and actual!=vals[tok]: return False
            if op=='>=' and (actual is None or actual<vals[tok]): return False
    return True

class LocalClient:
    def transact_write_items(self,TransactItems): return transact_write_items(TransactItems)
    def list_tables(self): return {'TableNames':list(KEYS)}
    def create_table(self,**kw): LocalDB().init(); return {}
    def get_waiter(self,*a): return type('W',(),{'wait':lambda self,**kw:None})()
