from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, current_user
from ..extensions import db, oauth
from ..models import User
from urllib.parse import urlparse, urljoin
bp = Blueprint('auth', __name__, url_prefix='/auth')
def is_safe_url(target):
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ('http','https') and ref_url.netloc == test_url.netloc
@bp.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        user = User.query.filter_by(email=email).first()
        if user and user.password_hash and check_password_hash(user.password_hash, password):
            login_user(user)
            nextp = request.args.get('next') or url_for('tips.index')
            return redirect(nextp if is_safe_url(nextp) else url_for('tips.index'))
        flash('Invalid credentials.')
    return render_template('login.html')
@bp.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        name = request.form.get('name','').strip()
        password = request.form.get('password','')
        if not email or not password:
            flash('Email and password required'); return redirect(url_for('auth.register'))
        if User.query.filter_by(email=email).first():
            flash('Email already registered'); return redirect(url_for('auth.register'))
        user = User(email=email, name=name, password_hash=generate_password_hash(password), provider='local')
        db.session.add(user); db.session.commit(); login_user(user); return redirect(url_for('tips.index'))
    return render_template('register.html')
@bp.route('/logout')
def logout(): logout_user(); return redirect(url_for('tips.index'))
def _register_oauth():
    google = oauth.register(
        name='google',
        client_id=current_app.config.get('OAUTH_GOOGLE_CLIENT_ID'),
        client_secret=current_app.config.get('OAUTH_GOOGLE_CLIENT_SECRET'),
        access_token_url='https://oauth2.googleapis.com/token',
        authorize_url='https://accounts.google.com/o/oauth2/v2/auth',
        api_base_url='https://www.googleapis.com/oauth2/v3/',
        client_kwargs={'scope':'openid email profile'}
    )
    github = oauth.register(
        name='github',
        client_id=current_app.config.get('OAUTH_GITHUB_CLIENT_ID'),
        client_secret=current_app.config.get('OAUTH_GITHUB_CLIENT_SECRET'),
        access_token_url='https://github.com/login/oauth/access_token',
        authorize_url='https://github.com/login/oauth/authorize',
        api_base_url='https://api.github.com/',
        client_kwargs={'scope':'user:email'}
    )

def register_oauth(app):
    oauth.register(
        name='google',
        client_id=app.config.get('OAUTH_GOOGLE_CLIENT_ID'),
        client_secret=app.config.get('OAUTH_GOOGLE_CLIENT_SECRET'),
        access_token_url='https://oauth2.googleapis.com/token',
        authorize_url='https://accounts.google.com/o/oauth2/v2/auth',
        api_base_url='https://www.googleapis.com/oauth2/v3/',
        client_kwargs={'scope': 'openid email profile'}
    )
    oauth.register(
        name='github',
        client_id=app.config.get('OAUTH_GITHUB_CLIENT_ID'),
        client_secret=app.config.get('OAUTH_GITHUB_CLIENT_SECRET'),
        access_token_url='https://github.com/login/oauth/access_token',
        authorize_url='https://github.com/login/oauth/authorize',
        api_base_url='https://api.github.com/',
        client_kwargs={'scope': 'user:email'}
    )


#_register_oauth()
@bp.route('/login/<provider>')
def oauth_login(provider):
    redirect_uri = url_for('auth.oauth_callback', provider=provider, _external=True)
    return oauth.create_client(provider).authorize_redirect(redirect_uri)
@bp.route('/callback/<provider>')
def oauth_callback(provider):
    client = oauth.create_client(provider); token = client.authorize_access_token()
    if provider == 'google':
        data = client.get('userinfo').json()
        email, name, avatar, pid = data.get('email'), data.get('name'), data.get('picture'), data.get('sub')
    else:
        me = client.get('user').json()
        email = me.get('email') or client.get('user/emails').json()[0]['email']
        name, avatar, pid = me.get('name') or me.get('login'), me.get('avatar_url'), str(me.get('id'))
    if not email: flash('Email not available'); return redirect(url_for('auth.login'))
    from sqlalchemy import or_
    user = User.query.filter(or_(User.email==email, User.provider_id==pid)).first()
    if not user:
        user = User(email=email, name=name, avatar_url=avatar, provider=provider, provider_id=pid)
        db.session.add(user); db.session.commit()
    login_user(user); return redirect(url_for('tips.index'))
