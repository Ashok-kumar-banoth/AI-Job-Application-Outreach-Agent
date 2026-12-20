"""Safe local CLI. No sending or network calls unless explicitly requested."""
import argparse, json, os
from pathlib import Path
from outreach.evidence import extract_candidate,extract_job,review_candidate,read_pages
from outreach.ranking import rank
from outreach.drafting import build_graph,groq_selector
from outreach.delivery import Envelope,Ledger,MockTransport,GmailTransport
from outreach.benchmark import load_fixture

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--resume",type=Path);parser.add_argument("--name");parser.add_argument("--jobs",type=Path)
    parser.add_argument("--model-dir",type=Path);parser.add_argument("--groq-model");parser.add_argument("--gmail-token",type=Path)
    parser.add_argument("--ledger",type=Path,default=Path("private/outreach.sqlite"))
    parser.add_argument("--suppress");args=parser.parse_args()
    if args.suppress:
        Ledger(args.ledger).suppress(args.suppress);print("Suppression recorded.");return
    if args.resume:
        if not args.name or not args.jobs: parser.error("Provide --name and --jobs with --resume")
        pages=read_pages(args.resume)
        original=extract_candidate("local",args.name,pages)
        for i,e in enumerate(original.evidence,1): print(i,e.quote)
        selection=input("Select evidence numbers separated by spaces (blank cancels): ").strip()
        if not selection:return
        try: accepted={original.evidence[int(i)-1].id for i in selection.split() if 1<=int(i)<=len(original.evidence)}
        except (ValueError,IndexError): parser.error("Invalid evidence selection")
        candidate=review_candidate(original,pages,accepted)
        jobs=[extract_job(j["id"],j["company"],j["title"],j["description"]) for j in json.loads(args.jobs.read_text(encoding="utf-8"))]
    else:
        candidates,jobs=load_fixture();candidate=candidates[0][0]
        if args.gmail_token:parser.error("Real sending is unavailable for synthetic demo")
    encoder=None
    if args.model_dir:
        from outreach.semantic import encoder as make_encoder
        encoder=make_encoder(args.model_dir)
    rankings=rank(candidate,jobs,encoder)
    for row in rankings["dense" if encoder else "bm25"][:5]:
        print(json.dumps(row,ensure_ascii=False))
    selected=input("Enter one job ID to draft (blank cancels): ").strip()
    if not selected:return
    job=next((j for j in jobs if j.id==selected),None)
    if job is None:parser.error("Unknown job")
    if args.groq_model:
        if input("Transmit reviewed role-related excerpts to Groq? Type YES: ")!="YES":return
        key=os.environ.get("GROQ_API_KEY")
        if not key:parser.error("Set GROQ_API_KEY locally")
        graph=build_graph(groq_selector(key,args.groq_model))
    else:graph=build_graph()
    final=graph.invoke({"candidate":candidate,"job":job})
    if final["status"]!="awaiting_approval":print("Abstained.");return
    draft=final["draft"];print(draft.subject+"\n\n"+draft.body)
    recipient=input("Explicitly permitted recipient email (blank cancels): ").strip()
    if not recipient:return
    mode="gmail" if args.gmail_token else "mock"
    if mode=="mock" and not recipient.endswith(".invalid"):parser.error("Use a synthetic .invalid address for mock mode")
    attachment=args.resume.read_bytes() if args.resume and args.resume.suffix.lower()==".pdf" else b""
    envelope=Envelope(recipient,draft.subject,draft.body,attachment)
    print(f"Recipient: {recipient}\nMode: {mode}\nAttachment: {len(attachment)} bytes")
    permitted=input("Confirm that recipient expects or permits this application (YES): ")=="YES"
    expected=f"APPROVE {mode} {envelope.digest()}"
    confirmation=input(f"Type exactly {expected} to approve: ")
    ledger=Ledger(args.ledger);token=ledger.approve(candidate,job,draft,envelope,mode,confirmation,recipient_expected_contact=permitted)
    transport=GmailTransport.from_token(args.gmail_token) if args.gmail_token else MockTransport()
    print(ledger.dispatch(envelope,token,transport))
if __name__=="__main__":main()
