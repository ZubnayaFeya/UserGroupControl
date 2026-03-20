import sqlite3
from datetime import datetime


class Database:
    def __init__(self, db_path='subscribers.db'):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Таблица подписчиков
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS subscribers (
                    user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            chat_id INTEGER,
            joined_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            # Таблица административных чатов
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS admin_chats (
                    chat_id INTEGER PRIMARY KEY,
            chat_title TEXT,
            added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.commit()

    def add_subscriber(self, user_id: int, username: str, first_name: str, last_name: str):
        """Добавление подписчика в базу данных"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO subscribers
                    (user_id, username, first_name, last_name)
                    VALUES (?, ?, ?, ?)
                ''', (user_id, username, first_name, last_name))
                conn.commit()
                return True
            except sqlite3.Error as e:
                print(f"Ошибка при добавлении подписчика: {e}")
                return False

    def get_all_subscribers(self):
        """Получение всех подписчиков из базы данных"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM subscribers ORDER BY joined_date DESC')
            return cursor.fetchall()

    def get_subscriber_count(self):
        """Получение количества подписчиков"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM subscribers')
            return cursor.fetchone()[0]

    def add_admin_chat(self, chat_id: int, chat_title: str):
        """Добавление чата, где бот — администратор"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO admin_chats (chat_id, chat_title)
                VALUES (?, ?)
            ''', (chat_id, chat_title))
            conn.commit()

    def get_admin_chats(self):
        """Получение списка чатов, где бот — администратор"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM admin_chats ORDER BY chat_title')
            return cursor.fetchall()

    def remove_admin_chat(self, chat_id: int):
        """Удаление чата из списка административных"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM admin_chats WHERE chat_id = ?', (chat_id,))
            conn.commit()
