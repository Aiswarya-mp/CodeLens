import mysql.connector

connection = mysql.connector.connect(
    host="localhost",
    user="codelens_user",
    password="codelens_pass",
    database="codelens"
)

print("Database connected successfully!")
