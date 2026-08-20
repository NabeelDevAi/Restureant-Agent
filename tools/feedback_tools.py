from db import get_connection
from datetime import datetime

def file_feedback(order_id,name,msg,rating=None):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO feedback(order_id,customer_name,message,rating,created_at)
    VALUES(%s,%s,%s,%s,%s)
    """,(order_id,name,msg,rating,datetime.now()))

    conn.commit()
    conn.close()

    return "Feedback saved. Thank you!"
