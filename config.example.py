# Change DB_PASSWORD to the password you chose while installing MySQL.
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "your_mysql_password",
    "database": "eventora",
}

# Used by Flask to sign the login cookie. Any long random text works.
SECRET_KEY = "change-this-to-any-long-random-text"
