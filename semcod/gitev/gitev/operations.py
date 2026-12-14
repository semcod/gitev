"""Read-only migration planning from GitEv using URIOps."""
def migration_plan(source,target,paths,*,state,principal,client_factory=None):
    from uriops.api import dispatch_logged
    return dispatch_logged('uriops://git/plan',{'source':str(source),'target':str(target),'paths':list(paths)},state=state,principal=principal,client_factory=client_factory)

def migration_plan_bus(source,target,paths,*,state,principal,runtime=None):
    from uriops.bus import call
    return call('uriops://git/plan', {'source':str(source),'target':str(target),'paths':list(paths)}, state=state,principal=principal,runtime=runtime)


def observed_migration_plan(source,target,paths,*,state,principal,events,runtime=None):
    """Publish only validated receipt references, never claim a code move."""
    result=migration_plan_bus(source,target,paths,state=state,principal=principal,runtime=runtime)
    events.emit('policy','Read-only migration plan receipt; execution not authorized',
                kind='BUS_PLAN_RECEIPT',process_uri='proc://uriops/git/plan/v1',
                plan_event_id=result['plan_event_id'],log_event_id=result['log_event_id'])
    return result
