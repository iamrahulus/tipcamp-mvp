from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from slugify import slugify
from datetime import datetime, timedelta
from ..extensions import db
from ..models import Tip, Vote, Comment, Tag, TipTag
bp = Blueprint('tips', __name__)
@bp.route('/')
def index():
    q = request.args.get('q','').strip()
    category = request.args.get('category','').strip()
    tag = request.args.get('tag','').strip()
    tips_query = Tip.query
    if q:
        like = f"%{q}%"; tips_query = tips_query.filter((Tip.title.ilike(like)) | (Tip.content.ilike(like)))
    if category: tips_query = tips_query.filter(Tip.category==category)
    if tag: tips_query = tips_query.join(TipTag, Tip.id==TipTag.tip_id).join(Tag).filter(Tag.name==tag)
    tips = tips_query.order_by(Tip.created_at.desc()).limit(50).all()
    cutoff = datetime.utcnow() - timedelta(hours=24)
    recent = Tip.query.filter(Tip.created_at >= cutoff).all()
    def score(t):
        hours = (datetime.utcnow() - t.created_at).total_seconds()/3600.0
        votes = Vote.query.filter_by(tip_id=t.id).count()
        return votes / ((hours+2)**1.5)
    top_24 = sorted(recent, key=score, reverse=True)[:10]
    categories = [c[0] for c in db.session.query(Tip.category).distinct().all() if c[0]]
    return render_template('index.html', tips=tips, top_24=top_24, q=q, category=category, tag=tag, categories=categories)
@bp.route('/submit', methods=['GET','POST'])
@login_required
def submit():
    if request.method == 'POST':
        title = request.form.get('title','').strip()
        content = request.form.get('content','').strip()
        category = request.form.get('category','').strip()
        tags = [t.strip() for t in request.form.get('tags','').split(',') if t.strip()]
        if not title or not content: flash('Title and tip are required.'); return redirect(url_for('tips.submit'))
        tip = Tip(title=title, content=content, category=category or None, author_id=current_user.id)
        base = slugify(title)[:180]; cand = base; i=1
        while Tip.query.filter_by(slug=cand).first(): i+=1; cand=f"{base}-{i}"
        tip.slug = cand; db.session.add(tip); db.session.flush()
        for name in tags:
            tag = Tag.query.filter_by(name=name).first() or Tag(name=name)
            db.session.add(tag); db.session.flush(); db.session.add(TipTag(tip_id=tip.id, tag_id=tag.id))
        db.session.commit(); flash('Thanks for sharing!'); return redirect(url_for('tips.detail', slug=tip.slug))
    return render_template('submit.html')
@bp.route('/t/<slug>', methods=['GET','POST'])
def detail(slug):
    tip = Tip.query.filter_by(slug=slug).first_or_404()
    if request.method == 'POST' and current_user.is_authenticated:
        content = request.form.get('content','').strip()
        if content: db.session.add(Comment(tip_id=tip.id, user_id=current_user.id, content=content)); db.session.commit(); return redirect(url_for('tips.detail', slug=slug))
    votes = Vote.query.filter_by(tip_id=tip.id).count()
    comments = Comment.query.filter_by(tip_id=tip.id).order_by(Comment.created_at.asc()).all()
    tag_names = [t.name for t in db.session.query(Tag).join(TipTag, Tag.id==TipTag.tag_id).filter(TipTag.tip_id==tip.id).all()]
    return render_template('tip_detail.html', tip=tip, votes=votes, comments=comments, tag_names=tag_names)
@bp.route('/vote/<int:tip_id>', methods=['POST'])
@login_required
def vote(tip_id):
    tip = Tip.query.get_or_404(tip_id)
    existing = Vote.query.filter_by(user_id=current_user.id, tip_id=tip.id).first()
    if existing: flash('You already voted for this tip.')
    else: db.session.add(Vote(user_id=current_user.id, tip_id=tip.id)); db.session.commit()
    return redirect(request.referrer or url_for('tips.index'))
