from db import get_connection
import json
from datetime import datetime

def place_order(name, phone, items):

    conn = get_connection()
    cur = conn.cursor()

    ids = ",".join(str(i) for i in items)

    cur.execute(f"SELECT price FROM menu WHERE id IN ({ids})")
    prices = cur.fetchall()

    total = sum(p[0] for p in prices)

    cur.execute("""
    INSERT INTO orders(customer_name,customer_contact,items,total_amount,status,created_at)
    VALUES(%s,%s,%s,%s,'placed',%s)
    """,(name,phone,json.dumps(items),total,datetime.now()))

    conn.commit()
    oid = cur.lastrowid
    conn.close()

    return f"Order placed! ID {oid}. Total Rs.{total}"

def track_order(oid):

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM orders WHERE id=%s",(oid,))
    o = cur.fetchone()
    conn.close()

    if not o:
        return "Order not found."

    return f"Order {o['id']} | Status: {o['status']} | Rs.{o['total_amount']}"
