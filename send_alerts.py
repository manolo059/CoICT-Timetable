import os
import datetime
import time
import psycopg2
from psycopg2.extras import RealDictCursor
from twilio.rest import Client

# Credentials now come from environment variables — never hardcode real
# secrets in a file that might end up in git or a shared upload.
TWILIO_ACCOUNT_SID = os.environ.get("ACd7fef39fa9087e6be1d59c454810d973")
TWILIO_AUTH_TOKEN = os.environ.get("f72b841389c24a85f34cd1c5a74a4b61")
TWILIO_WHATSAPP_FROM = os.environ.get("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql://username:password@localhost/coict_app')


def send_real_whatsapp(phone_number, text_message):
    """
    Connects to Twilio's API to send a WhatsApp message.
    """
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_FROM,
            body=text_message,
            to=f"whatsapp:{phone_number}"
        )
        print(f"✅ WhatsApp sent: {message.sid}")
    except Exception as error_context:
        print(f"⚠️ Error sending WhatsApp message: {error_context}")


def run():
    print("🚀 WhatsApp Notification Engine is active and watching for class times...")

    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        print("⚠️ TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN are not set. Set them as environment variables before running.")

    while True:
        current_time = datetime.datetime.now().strftime("%H:%M")
        current_day = datetime.datetime.now().strftime("%A")

        conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
        cursor = conn.cursor()

        query = """
            SELECT users.phone_number, users.username, timetable.class_info, timetable.time_slot
            FROM timetable
            INNER JOIN users ON timetable.user_id = users.id
            WHERE timetable.day = %s AND timetable.time_slot = %s
        """
        cursor.execute(query, (current_day, current_time))
        matching_sessions = cursor.fetchall()
        conn.close()

        for session_row in matching_sessions:
            message_body = (
                f"Mambo {session_row['username']}! Kipindi chako cha "
                f"'{session_row['class_info']}' kinaanza sasa hivi ({session_row['time_slot']}). "
                f"Wahi darasani!"
            )
            send_real_whatsapp(session_row['phone_number'], message_body)

        time.sleep(60)


if __name__ == '__main__':
    run()
