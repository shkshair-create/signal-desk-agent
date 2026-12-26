"""Read-only render and GitHub artifact status; no YouTube claim."""
BASE='https://api.github.com/repos/shkshair-create/signal-desk-agent/actions'
WEB='https://github.com/shkshair-create/signal-desk-agent/actions/runs/'
STATUSES={'queued','in_progress','completed','requested','waiting','pending'}
OUTCOMES={'success','failure','cancelled','timed_out','action_required','neutral','skipped','stale','startup_failure'}


def video_status(fetch):
    try:
        runs=fetch(BASE+'/workflows/video.yml/runs?branch=main&per_page=1')['workflow_runs']
        if not runs:return 'Bhai, no main-branch video run found.'
        run=runs[0]; rid=run['id']; state=run.get('status'); conclusion=run.get('conclusion')
        if type(rid) is not int or rid<=0:raise ValueError('run id')
        detail=state if state in STATUSES else 'unknown'
        if state=='completed' and conclusion in OUTCOMES:detail+=' / '+conclusion
    except (OSError,ValueError,TypeError,KeyError,IndexError):
        return 'Bhai, GitHub video status unavailable.'
    label='unverified'
    try:
        rows=fetch(BASE+'/runs/'+str(rid)+'/artifacts?per_page=100')['artifacts']
        matches=[a for a in rows if a.get('name')=='signal-desk-video']
        if any(a.get('expired') is False for a in matches):label='listed as available'
        elif matches and all(a.get('expired') is True for a in matches):label='expired'
        elif not matches:label='not listed'
    except (OSError,ValueError,TypeError,KeyError,AttributeError):pass
    return f'Video render workflow: {detail}\nGitHub video artifact: {label}\nYouTube upload: not tracked by this workflow.\nRun: {WEB}{rid}'
