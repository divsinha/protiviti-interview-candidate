import smtplib
from email.mime.text import MIMEText

msg = MIMEText('Test email from Protiviti Interview Agent')
msg['Subject'] = 'SMTP Test'
msg['From'] = 'sinha.dibyojyoti@gmail.com'
msg['To'] = 'divyojyoti.sinha@protivitiglobal.in'

with smtplib.SMTP('smtp.gmail.com', 587) as server:
    server.starttls()
    server.login('sinha.dibyojyoti@gmail.com', 'agkhqhaporuqkdmr')
    server.send_message(msg)
    print('Email sent successfully!')