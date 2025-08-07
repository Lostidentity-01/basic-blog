import smtplib

test_mail = ""
email = ""
password = ""
# conn = smtplib.SMTP('smtp.gmail.com', 587)

def send_email(user):
    conn = smtplib.SMTP('smtp.gmail.com', 587)
    conn.starttls()
    conn.login(email, password)
    conn.sendmail(from_addr=email, to_addrs=user.email, msg=f"Your Otp is {user.otp}")
    conn.close()
    return True