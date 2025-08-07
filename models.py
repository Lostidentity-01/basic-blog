from datetime import datetime
import random
from main import db,app





otp = ""

print(datetime.now().strftime("%Y-%m-%d %H:%M:%S").split(" ")[1].split(":")[1])
print(datetime.now().strftime("%Y-%m-%d %H:%M:%S").split(" ")[1])

for _ in range(6):
    otp += str(random.randint(0, 9))
