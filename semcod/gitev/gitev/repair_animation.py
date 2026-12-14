"""Bounded, opt-in historical diff projection; never executes rollback."""
import difflib


def emit_diff(events, before, after, side, file, kind):
    lines = list(difflib.unified_diff(before.decode('utf-8').splitlines(), after.decode('utf-8').splitlines(), fromfile=side+'/'+str(file)+' before', tofile=side+'/'+str(file)+' after', lineterm=''))
    # Code content is opt-in. The event sink bounds each message.
    events.emit('architecture', kind+' '+side+'/'+str(file), kind=kind)
    for line in lines[:200]:
        events.emit('architecture', line, kind='REPAIR_DIFF_LINE')
    if len(lines)>200:
        events.emit('architecture','[diff truncated]',kind='REPAIR_DIFF_LINE')
