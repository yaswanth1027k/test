import argparse
import json
from pathlib import Path
from .dataset import audit,build,load_json,save_json
from .providers import read_predictions,run_provider
from .score import baselines,score

def main():
    parser=argparse.ArgumentParser(prog="python -m aisleproof",description="Generate and audit visual routing tests.")
    sub=parser.add_subparsers(dest="action",required=True)
    p=sub.add_parser("generate"); p.add_argument("folder",type=Path); p.add_argument("--seed",type=int,default=42); p.add_argument("--groups",type=int,default=12)
    p=sub.add_parser("verify"); p.add_argument("folder",type=Path)
    p=sub.add_parser("baselines"); p.add_argument("folder",type=Path); p.add_argument("output",type=Path)
    p=sub.add_parser("score"); p.add_argument("folder",type=Path); p.add_argument("predictions",type=Path)
    p=sub.add_parser("ask"); p.add_argument("folder",type=Path); p.add_argument("output",type=Path)
    p.add_argument("--provider",choices=["openai","gemini"],required=True);p.add_argument("--model",required=True)
    p.add_argument("--limit",type=int,default=6,help="Maximum new requests per invocation")
    p=sub.add_parser("demo");p.add_argument("folder",type=Path);p.add_argument("output",type=Path)
    args=parser.parse_args()
    if args.action == "generate":
        result=build(args.folder,args.seed,args.groups)
    elif args.action == "verify":
        result=audit(args.folder)
    elif args.action == "score":
        result=score(load_json(args.folder/"key.json"),read_predictions(args.predictions))
    elif args.action == "ask":
        result=run_provider(args.folder,args.output,args.provider,args.model,args.limit)
    elif args.action == "baselines":
        args.output.mkdir(parents=True,exist_ok=True)
        result={}
        for name,predictions in baselines(args.folder).items():
            result[name]=score(load_json(args.folder/"key.json"),predictions)
            save_json(args.output/(name+"-predictions.json"),predictions)
        save_json(args.output/"baseline-scores.json",result)
    else:
        from .demo import export_demo
        export_demo(args.folder,args.output)
        result={"demo":str(args.output)}
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
