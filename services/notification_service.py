"""
Bank Transaction Management System (BTMS)
Notification Service (services/notification_service.py)
Handles customer and employee alert messages and notifications.
"""

from datetime import datetime
from database import db
from database.db import _standby_db, is_standby

def get_user_notifications(user_id: int, user_type: str = 'CUSTOMER'):
    """Retrieves notifications for the specified user."""
    if is_standby():
        notifs = [n for n in _standby_db.notifications if n['user_id'] == user_id and n['user_type'] == user_type]
        notifs.sort(key=lambda x: x['created_at'], reverse=True)
        return notifs

    query = """
        SELECT * FROM NOTIFICATION
        WHERE user_id = %s AND user_type = %s
        ORDER BY created_at DESC
    """
    return db.execute_query(query, (user_id, user_type), fetchall=True) or []

def mark_notification_read(notification_id: int):
    """Marks a notification as read."""
    if is_standby():
        for n in _standby_db.notifications:
            if n['notification_id'] == notification_id:
                n['is_read'] = True
                return True
        return False

    query = "UPDATE NOTIFICATION SET is_read = TRUE WHERE notification_id = %s"
    db.execute_query(query, (notification_id,), commit=True)
    return True

def create_notification(user_id: int, user_type: str, title: str, message: str):
    """Creates a new in-app notification."""
    if is_standby():
        _standby_db.notifications.append({
            'notification_id': len(_standby_db.notifications) + 1,
            'user_id': user_id,
            'user_type': user_type,
            'title': title,
            'message': message,
            'is_read': False,
            'created_at': datetime.now()
        })
        return True

    query = """
        INSERT INTO NOTIFICATION (user_id, user_type, title, message)
        VALUES (%s, %s, %s, %s)
    """
    db.execute_query(query, (user_id, user_type, title, message), commit=True)
    return True
