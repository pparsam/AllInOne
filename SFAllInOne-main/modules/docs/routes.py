from flask import render_template
from . import bp

@bp.route('/quick-start')
def quick_start():
    """Quick Start Guide"""
    return render_template('docs/quick_start.html')

@bp.route('/case-study')
def case_study():
    """Case Study Documentation"""
    return render_template('docs/case_study.html')

@bp.route('/user-guide')
def user_guide():
    """User Guide Documentation"""
    return render_template('docs/user_guide.html')

@bp.route('/api-reference')
def api_reference():
    """API Reference Documentation"""
    return render_template('docs/api_reference.html')

@bp.route('/troubleshooting')
def troubleshooting():
    """Troubleshooting Guide"""
    return render_template('docs/troubleshooting.html')
