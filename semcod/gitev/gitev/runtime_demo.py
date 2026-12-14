import argparse
import json
from gitev.live import Events
from uriops.runtime import experiment

def main():
    p=argparse.ArgumentParser(description='Generated fixture experiment; requires native URIBus')
    p.add_argument('--out',required=True); p.add_argument('--events',required=True); p.add_argument('--trace',default='fixture-001')
    a=p.parse_args(); print(json.dumps(experiment(a.out,emit=Events(a.events,a.trace).emit),indent=2))
if __name__=='__main__': main()
