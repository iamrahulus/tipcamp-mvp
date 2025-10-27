import os
from dotenv import load_dotenv
def load_config(app):
    load_dotenv()
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY','dev-key')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL','sqlite:///tipcamp.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SERVER_NAME'] = os.getenv('SERVER_NAME')
    app.config['PREFERRED_URL_SCHEME'] = os.getenv('PREFERRED_URL_SCHEME','http')
    app.config['OAUTH_GOOGLE_CLIENT_ID'] = os.getenv('OAUTH_GOOGLE_CLIENT_ID')
    app.config['OAUTH_GOOGLE_CLIENT_SECRET'] = os.getenv('OAUTH_GOOGLE_CLIENT_SECRET')
    app.config['OAUTH_GITHUB_CLIENT_ID'] = os.getenv('OAUTH_GITHUB_CLIENT_ID')
    app.config['OAUTH_GITHUB_CLIENT_SECRET'] = os.getenv('OAUTH_GITHUB_CLIENT_SECRET')
