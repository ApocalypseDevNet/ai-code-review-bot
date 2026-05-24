"use client";
import { useState, useEffect, useCallback } from "react";

const CATEGORIES = [
  { id: "security", name: "Security Scanner", color: "#ef4444", icon: "🛡️", model: "MiMo V2.5 Pro" },
  { id: "performance", name: "Performance Analyzer", color: "#f59e0b", icon: "⚡", model: "MiMo V2.5 Pro" },
  { id: "quality", name: "Quality Checker", color: "#3b82f6", icon: "🔍", model: "Claude Sonnet" },
  { id: "fix", name: "Fix Suggester", color: "#22c55e", icon: "🔧", model: "DeepSeek V3" },
];

const SAMPLE_PRS = [
  { repo: "acme/api-gateway", pr: 142, title: "Add rate limiting middleware", files: 5 },
  { repo: "acme/auth-service", pr: 89, title: "JWT refresh token rotation", files: 3 },
  { repo: "acme/data-pipeline", pr: 201, title: "Optimize batch insert queries", files: 7 },
  { repo: "acme/web-app", pr: 55, title: "Fix XSS in comment renderer", files: 2 },
  { repo: "acme/infra", pr: 312, title: "Add Redis caching layer", files: 4 },
];

const ISSUE_TEMPLATES = {
  security: [
    { title: "SQL Injection", desc: "User input concatenated into SQL query without parameterization", sev: "critical" },
    { title: "Hardcoded API Key", desc: "API key found in source code", sev: "critical" },
    { title: "Missing CSRF Protection", desc: "POST endpoint lacks CSRF token validation", sev: "warning" },
    { title: "Weak Password Hashing", desc: "Using MD5 instead of bcrypt for password storage", sev: "critical" },
  ],
  performance: [
    { title: "N+1 Query Detected", desc: "Loop executes database query on each iteration", sev: "warning" },
    { title: "Missing Index", desc: "WHERE clause column not indexed", sev: "warning" },
    { title: "Blocking I/O in Async", desc: "Synchronous file read inside async function", sev: "suggestion" },
  ],
  quality: [
    { title: "Missing Error Handling", desc: "Bare except clause catches all exceptions silently", sev: "warning" },
    { title: "No Type Hints", desc: "Public function missing parameter and return types", sev: "suggestion" },
    { title: "Well-Structured Code", desc: "Clean separation of concerns and good naming", sev: "positive" },
    { title: "Missing Docstring", desc: "Exported function lacks documentation", sev: "suggestion" },
  ],
  fix: [
    { title: "Use Parameterized Query", desc: "Replace string concatenation with $1 placeholders", sev: "fix" },
    { title: "Move to Environment Variable", desc: "Replace hardcoded key with os.getenv()", sev: "fix" },
  ],
};

function ri(min: number, max: number) { return Math.floor(Math.random() * (max - min + 1)) + min; }

interface ReviewRun {
  id: string; repo: string; pr: number; title: string;
  files: number; issues: {cat: string; title: string; desc: string; sev: string; file: string; line: number}[];
  status: "running" | "completed"; tokens: number; time: number;
  agentStatus: Record<string, "pending"|"running"|"completed">;
}

function genRun(): ReviewRun {
  const pr = SAMPLE_PRS[ri(0, SAMPLE_PRS.length-1)];
  const id = Math.random().toString(36).slice(2,8);
  const issues: ReviewRun["issues"] = [];
  for (const [cat, templates] of Object.entries(ISSUE_TEMPLATES)) {
    const count = ri(0, Math.min(2, templates.length));
    for (let i = 0; i < count; i++) {
      const t = templates[ri(0, templates.length-1)];
      issues.push({ cat, ...t, file: ["src/middleware.py","app/handlers.ts","lib/auth.go","db/queries.sql","utils/parser.py"][ri(0,4)], line: ri(10,200) });
    }
  }
  return { id, repo: pr.repo, pr: pr.pr, title: pr.title, files: pr.files, issues, status: "running", tokens: 0, time: 0, agentStatus: {security:"pending",performance:"pending",quality:"pending",fix:"pending"} };
}

export default function Dashboard() {
  const [runs, setRuns] = useState<ReviewRun[]>([]);
  const [active, setActive] = useState<ReviewRun|null>(null);
  const [stats, setStats] = useState({ reviews: 0, issues: 0, criticals: 0, avgTime: 0 });

  const simulate = useCallback(() => {
    const run = genRun();
    setActive(run);
    setRuns(p => [run,...p].slice(0,8));
    const agents = ["security","performance","quality","fix"];
    agents.forEach((a, i) => {
      setTimeout(() => setActive(p => p && p.id===run.id ? {...p, agentStatus: {...p.agentStatus, [a]:"running"}} : p), (i*1500)+500);
      setTimeout(() => setActive(p => {
        if (!p || p.id!==run.id) return p;
        const updated = {...p, agentStatus: {...p.agentStatus, [a]:"completed" as const}, tokens: p.tokens+ri(600,2500)};
        const done = Object.values(updated.agentStatus).every(s=>s==="completed");
        if (done) {
          updated.status = "completed";
          updated.time = ri(3,12);
          setStats(s => ({reviews:s.reviews+1, issues:s.issues+updated.issues.length, criticals:s.criticals+updated.issues.filter(i=>i.sev==="critical").length, avgTime:Math.round(((s.avgTime*s.reviews+updated.time)/(s.reviews+1))*10)/10}));
        }
        return updated;
      }), (i*1500)+ri(2000,4000));
    });
  }, []);

  useEffect(() => { simulate(); const t = setInterval(simulate, 15000); return () => clearInterval(t); }, [simulate]);

  const sevColor = (s: string) => ({critical:"#ef4444",warning:"#f59e0b",suggestion:"#3b82f6",positive:"#22c55e",fix:"#a855f7"}[s]||"#525252");

  return (
    <div style={{maxWidth:1200,margin:"0 auto",padding:"24px 16px"}}>
      <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:32}}>
        <div>
          <h1 style={{fontSize:28,fontWeight:700,margin:0,letterSpacing:-1}}>AI Code Review Bot</h1>
          <p style={{color:"#737373",margin:"4px 0 0",fontSize:14}}>Multi-Agent Security · Performance · Quality Pipeline</p>
        </div>
        <div style={{display:"flex",gap:8,alignItems:"center"}}><span style={{width:8,height:8,borderRadius:"50%",background:"#22c55e",display:"inline-block"}}/><span style={{fontSize:13,color:"#737373"}}>Live</span></div>
      </div>

      <div style={{display:"grid",gridTemplateColumns:"repeat(4,1fr)",gap:12,marginBottom:24}}>
        {[{l:"Reviews",v:stats.reviews},{l:"Issues Found",v:stats.issues},{l:"Critical",v:stats.criticals},{l:"Avg Time (s)",v:stats.avgTime}].map(m=>(
          <div key={m.l} style={{background:"#171717",borderRadius:12,padding:"16px 20px",border:"1px solid #262626"}}>
            <div style={{fontSize:12,color:"#737373",marginBottom:4}}>{m.l}</div>
            <div style={{fontSize:24,fontWeight:700}}>{m.v}</div>
          </div>
        ))}
      </div>

      <div style={{background:"#171717",borderRadius:12,padding:20,border:"1px solid #262626",marginBottom:24}}>
        <h2 style={{fontSize:16,fontWeight:600,margin:"0 0 16px"}}>Review Agents</h2>
        <div style={{display:"grid",gridTemplateColumns:"repeat(4,1fr)",gap:12}}>
          {CATEGORIES.map(c=>{
            const st = active?.agentStatus[c.id]||"pending";
            return (
              <div key={c.id} style={{background:"#0a0a0a",borderRadius:10,padding:16,border:`1px solid ${st==="running"?c.color:"#262626"}`,transition:"border-color 0.3s"}}>
                <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:8}}>
                  <span style={{fontSize:24}}>{c.icon}</span>
                  <span style={{width:8,height:8,borderRadius:"50%",background:{pending:"#525252",running:"#facc15",completed:"#22c55e"}[st],display:"inline-block",boxShadow:st==="running"?"0 0 8px #facc15":"none"}}/>
                </div>
                <div style={{fontSize:14,fontWeight:600,marginBottom:2}}>{c.name}</div>
                <div style={{fontSize:11,color:"#737373"}}>{c.model}</div>
              </div>
            );
          })}
        </div>
      </div>

      {active && (
        <div style={{background:"#171717",borderRadius:12,padding:20,border:"1px solid #262626",marginBottom:24}}>
          <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:16}}>
            <h2 style={{fontSize:16,fontWeight:600,margin:0}}>Current Review</h2>
            <span style={{fontSize:12,color:active.status==="completed"?"#22c55e":"#facc15",fontWeight:600}}>{active.status==="completed"?"✓ COMPLETED":"● RUNNING"}</span>
          </div>
          <div style={{fontSize:14,color:"#a3a3a3",marginBottom:16,padding:"10px 14px",background:"#0a0a0a",borderRadius:8,borderLeft:"3px solid #ef4444"}}>
            {active.repo}#{active.pr} — {active.title} ({active.files} files)
          </div>
          {active.issues.length > 0 && (
            <div style={{display:"flex",flexDirection:"column",gap:6,marginBottom:12}}>
              {active.issues.map((iss,i)=>(
                <div key={i} style={{display:"flex",alignItems:"center",gap:10,padding:"6px 12px",background:"#0a0a0a",borderRadius:6,fontSize:12}}>
                  <span style={{width:8,height:8,borderRadius:"50%",background:sevColor(iss.sev),flexShrink:0}}/>
                  <span style={{color:"#a3a3a3",flex:1}}><b>{iss.title}</b> — {iss.desc}</span>
                  <span style={{color:"#525252",fontSize:11}}>{iss.file}:{iss.line}</span>
                </div>
              ))}
            </div>
          )}
          <div style={{fontSize:13,color:"#737373",textAlign:"right"}}>{active.tokens.toLocaleString()} tokens{active.time>0 && ` · ${active.time}s`}</div>
        </div>
      )}

      <div style={{background:"#171717",borderRadius:12,padding:20,border:"1px solid #262626"}}>
        <h2 style={{fontSize:16,fontWeight:600,margin:"0 0 16px"}}>Review History</h2>
        {runs.length===0?<div style={{color:"#525252",fontSize:14,textAlign:"center",padding:20}}>Waiting for first PR...</div>:(
          <div style={{display:"flex",flexDirection:"column",gap:8}}>
            {runs.map(r=>(
              <div key={r.id} style={{display:"flex",alignItems:"center",gap:12,padding:"10px 14px",background:"#0a0a0a",borderRadius:8,fontSize:13}}>
                <span style={{width:8,height:8,borderRadius:"50%",background:r.status==="completed"?"#22c55e":"#facc15",flexShrink:0}}/>
                <span style={{flex:1,color:"#a3a3a3",overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"}}>{r.repo}#{r.pr} — {r.title}</span>
                <span style={{color: r.issues.some(i=>i.sev==="critical")?"#ef4444":"#737373",fontSize:12}}>{r.issues.length} issues</span>
                <span style={{color:"#525252",fontSize:11}}>{r.id}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div style={{marginTop:24,textAlign:"center",fontSize:12,color:"#404040"}}>Powered by Xiaomi MiMo V2.5 · Multi-Agent Code Review Pipeline</div>
    </div>
  );
}