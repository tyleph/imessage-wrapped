from check_messages import *


def test_scan():
    db = sqlite3.connect(':memory:')
    db.executescript("""
    CREATE TABLE message(guid,is_from_me,text,attributedBody,associated_message_type,
      associated_message_guid,item_type,service,date);
    CREATE TABLE chat_message_join(message_id,chat_id);
    INSERT INTO chat_message_join VALUES(1,1),(1,2);
    """)
    raw = MARKER.encode()
    blob = b'\x04\x0bstreamtyped\x01+' + bytes([len(raw)]) + raw
    t = int(datetime(2026, 3, 1).timestamp()) - EPOCH
    for i, (date, service, code) in enumerate([
        (t*10**9,'iMessage',0),(t+1,'iMessage',2000),(t+2,'iMessage',3000),
        (t-1,'iMessage',0),(t,'SMS',0),(t+32*86400,'iMessage',0)]):
        db.execute('INSERT INTO message VALUES(?,1,NULL,?,?,?,0,?,?)',
                   (str(i),blob,code,'p:0/0',service,date))
    c,r,p = scan(db,2026,3)
    assert c['rows']==3 and c['body']==c['marker_body']==1
    assert r==p=={'add_love':1,'remove_love':1}
    assert scan(db,2026)[0]['rows']==5 and not scan(db,2025)[0]['rows']
    assert body_text(blob[:-1]) is None
    db.close()


if __name__ == '__main__':
    test_scan()
    print('Synthetic checks passed')
