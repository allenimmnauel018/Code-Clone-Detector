#!/usr/bin/env python3
"""
Hierarchical 4-type clone detector (fixed Type-1)
"""

from __future__ import annotations
import ast, os, re, json, argparse
from difflib import SequenceMatcher
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# Optional heavy dependency for Type-4 embeddings
try:
    import torch
    from transformers import RobertaTokenizer, RobertaModel
except Exception:
    torch = None
    RobertaTokenizer = None
    RobertaModel = None

# -----------------------
# Config / thresholds
# -----------------------
MIN_FUNC_LINES = 8
MIN_TOKENS_FOR_EMBED = 8
TYPE1_THRESH = 0.9999
TYPE2_THRESH = 0.90
TYPE3_THRESH = 0.75
TYPE4_THRESH = 0.99
CLOSE_DELTA = 0.10    
MIN_STRUCT_FOR_EMBED = 0.60
# -----------------------
# Helpers
# -----------------------
IDENT_RE = re.compile(r"\b[A-Za-z_]\w*\b")
C_JAVA_KEYWORDS = {
    "int","float","double","char","long","short","void","unsigned","signed",
    "if","else","for","while","do","switch","case","default","break","continue",
    "return","static","public","private","protected","class","struct","sizeof",
    "new","this","true","false","null","final","const","enum","typedef","goto",
    "import","package","throws","try","catch","finally","throw","interface",
    "extends","implements","volatile","synchronized","abstract","inline"
}

def seq_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0

def cosine_sim_vec(a, b) -> float:
    try:
        import numpy as np
        if a is None or b is None: return 0.0
        a_np = np.asarray(a, dtype=float)
        b_np = np.asarray(b, dtype=float)
        denom = (np.linalg.norm(a_np) * np.linalg.norm(b_np))
        return float(a_np.dot(b_np)/denom) if denom != 0 else 0.0
    except Exception:
        return 0.0


# -----------------------
# Strip comments & whitespace (Type-1)
# -----------------------
def strip_comments_whitespace_exact(code: str, ext: str = ".py") -> str:
    s = code
    if ext == ".py":
        # remove full-line comments
        s = re.sub(r'(?m)^\s*#.*$', '', s)
        # remove inline comments
        s = re.sub(r'#.*', '', s)
        # remove triple-quoted strings / docstrings
        s = re.sub(r'(?s)("""|\'\'\')[\s\S]*?\1', '', s)
    else:
        # C/Java block comments
        s = re.sub(r'(?s)/\*.*?\*/', '', s)
        # remove // comments
        s = re.sub(r'//.*$', '', s, flags=re.MULTILINE)
        # remove string literals
        s = re.sub(r'"(?:\\.|[^"\\])*"', '""', s)
        s = re.sub(r"'(?:\\.|[^'\\])*'", "''", s)
    # collapse all whitespace
    return "".join(s.split())

# -----------------------
# Helper: remove function name from signature (for Type-1 comparisons)
# -----------------------
def remove_signature_name(code: str, ext: str, func_name: str) -> str:
    """
    Replace the function name in the top-level signature with a placeholder
    so that exact (Type-1) matching ignores only the function name.
    Works for simple Python and C/Java signatures.
    """
    if not func_name:
        return code

    try:
        if ext == ".py":
            # handle async def and regular def, keep params but replace name
            # also handle possible leading decorators by searching for the first 'def'
            def_pattern = re.compile(r'(^\s*(?:@.*\n\s*)*(?:async\s+)?def\s+)' + re.escape(func_name) + r'(\s*\()', re.MULTILINE)
            code, n = def_pattern.subn(r'\1FUNCNAME\2', code, count=1)
            return code
        else:
            # C/Java-like: replace the first occurrence of `name(` in a function signature
            # attempt to match a return-type + name + '(' pattern
            sig_pattern = re.compile(r'(\b[\w\[\]<>]+\s+)+(' + re.escape(func_name) + r')\s*\(', re.MULTILINE)
            code, n = sig_pattern.subn(lambda m: m.group(0).replace(func_name, "FUNCNAME", 1), code, count=1)
            # fallback: if not matched, do a simple replace of 'name(' to 'FUNCNAME(' for first occurrence
            if n == 0:
                code = re.sub(re.escape(func_name) + r'\s*\(', 'FUNCNAME(', code, count=1)
            return code
    except Exception:
        return code

# -----------------------
# Identifier normalization (Type-2)
# -----------------------
def normalize_python_identifiers(code: str) -> str:
    try:
        tree = ast.parse(code)
    except Exception:
        return "".join(code.split())

    mapping = {}
    counter = 0

    class Renamer(ast.NodeTransformer):
        def visit_FunctionDef(self, node: ast.FunctionDef):
            nonlocal counter
            # normalize function name
            if node.name not in {"True", "False", "None"}:
                if node.name not in mapping:
                    mapping[node.name] = f"FUNC{counter}"
                    counter += 1
                node.name = mapping[node.name]
            # rename args & body
            self.generic_visit(node)
            return node

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
            return self.visit_FunctionDef(node)  # handle async defs too

        def visit_Name(self, node):
            nonlocal counter
            if isinstance(node.ctx, (ast.Store, ast.Load, ast.Del)):
                if node.id not in {"True", "False", "None"}:
                    if node.id not in mapping:
                        mapping[node.id] = f"VAR{counter}"
                        counter += 1
                    node.id = mapping[node.id]
            return node

        def visit_arg(self, node):
            nonlocal counter
            if node.arg not in mapping:
                mapping[node.arg] = f"VAR{counter}"
                counter += 1
            node.arg = mapping[node.arg]
            return node

    try:
        new_tree = Renamer().visit(tree)
        ast.fix_missing_locations(new_tree)
        normalized = ast.unparse(new_tree) if hasattr(ast, "unparse") else code
        return "".join(normalized.split())
    except Exception:
        return "".join(code.split())

def normalize_c_java_identifiers(code: str) -> str:
    tokens = IDENT_RE.findall(code)
    mapping = {}
    counter = 0
    for t in tokens:
        if t in C_JAVA_KEYWORDS or re.fullmatch(r'\d+', t):
            continue
        if t not in mapping:
            mapping[t] = f"VAR{counter}"
            counter += 1
    return IDENT_RE.sub(lambda m: mapping.get(m.group(0), m.group(0)), code).replace(" ","")

def normalize_identifiers(code: str, ext: str) -> str:
    return normalize_python_identifiers(code) if ext == ".py" else normalize_c_java_identifiers(code)

# -----------------------
# Structural signature (Type-3)
# -----------------------
CONTROL_KEYWORDS = {'if','else','for','while','do','switch','case','return','break','continue'}
OPERATORS = {'+','-','*','/','%','=','==','!=','<','>','<=','>=','&&','||'}

def structural_signature_agnostic(code: str) -> str:
    """
    Compact structural token sequence:
    - string literals -> STR
    - numbers -> NUM
    - all identifier names -> VAR   (single token)
    - control keywords and operators preserved
    """
    code = re.sub(r'"(?:\\.|[^"\\])*"', 'STR', code)
    code = re.sub(r"'(?:\\.|[^'\\])*'", 'STR', code)
    code = re.sub(r'\b\d+(\.\d+)?\b', 'NUM', code)

    # include common punctuation in tokens
    tokens = re.findall(r'\b\w+\b|==|!=|<=|>=|&&|\|\||[+\-*/%<>=;{}(),:\[\]]', code)

    normalized_tokens = []
    for tok in tokens:
        if tok in CONTROL_KEYWORDS or tok in OPERATORS or tok in {'(',')','{','}',';',',','[',']',':'}:
            normalized_tokens.append(tok)
        elif re.fullmatch(r'\w+', tok):
            # map every identifier-like token to a single VAR token
            normalized_tokens.append("VAR")
        else:
            normalized_tokens.append(tok)
    return ' '.join(normalized_tokens)

def token_seq_similarity(a: str, b: str) -> float:
    a_tokens = a.split()
    b_tokens = b.split()
    return SequenceMatcher(None, a_tokens, b_tokens).ratio() if a_tokens and b_tokens else 0.0


# -----------------------
# Function container
# -----------------------
@dataclass
class Function:
    name: str
    code: str
    file_path: str
    start_line: int
    end_line: int
    ext: str

# -----------------------
# Function extraction
# -----------------------
FUNC_SIG_RE = re.compile(r"^\s*(?:[\w\[\]<>]+\s+)+([A-Za-z_]\w*)\s*\([^)]*\)\s*\{", re.MULTILINE)

def find_matching_brace(source: str, start_pos: int) -> int:
    stack = []
    i = start_pos
    while i < len(source):
        if source[i] == "{": stack.append("{")
        elif source[i] == "}":
            if not stack: return i
            stack.pop()
            if not stack: return i
        i += 1
    return len(source)-1

def extract_functions_from_file(path: str) -> List[Function]:
    ext = os.path.splitext(path)[1].lower()
    with open(path,"r",encoding="utf-8",errors="ignore") as f:
        src = f.read()
    funcs = []
    if ext == ".py":
        try:
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    start = node.lineno
                    end = getattr(node,"end_lineno",start+len(node.body))
                    code_lines = src.splitlines()
                    funcs.append(Function(node.name,"\n".join(code_lines[start-1:end]),path,start,end,ext))
        except Exception:
            lines = src.splitlines()
            cur_name=None; cur_lines=[]; start=0
            for idx,line in enumerate(lines):
                m = re.match(r'^\s*def\s+([A-Za-z_]\w*)\s*\(',line)
                if m:
                    if cur_name: funcs.append(Function(cur_name,"\n".join(cur_lines),path,start,idx,ext))
                    cur_name = m.group(1); cur_lines=[line]; start=idx+1
                elif cur_name:
                    cur_lines.append(line)
            if cur_name: funcs.append(Function(cur_name,"\n".join(cur_lines),path,start,len(lines),ext))
    else:
        for m in FUNC_SIG_RE.finditer(src):
            name = m.group(1)
            brace_pos = src.find("{",m.end()-1)
            if brace_pos==-1: continue
            end_pos = find_matching_brace(src,brace_pos)
            start_line = src[:m.start()].count("\n")+1
            end_line = src[:end_pos+1].count("\n")+1
            func_code = src[m.start():end_pos+1]
            first_token = src[m.start():m.end()].strip().split()[0]
            if first_token in {"if","for","while","switch","else","case","do"}: continue
            funcs.append(Function(name,func_code,path,start_line,end_line,ext))
    return funcs

# -----------------------
# CodeBERT embedder (Type-4)
# -----------------------
class CodeBERTEmbedder:
    def __init__(self, model_name: str="microsoft/codebert-base"):
        self.available=False
        if torch is None or RobertaTokenizer is None or RobertaModel is None: return
        try:
            print(f"Loading CodeBERT model '{model_name}' …")
            self.tokenizer = RobertaTokenizer.from_pretrained(model_name)
            self.model = RobertaModel.from_pretrained(model_name)
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model.to(self.device).eval() # type: ignore
            self.available=True
        except Exception as e:
            print("Warning: CodeBERT load failed:", e)
            self.available=False

    def embed_batch(self,texts: List[str]):
        if not self.available: raise RuntimeError("Embedder not available")
        vecs=[]
        with torch.no_grad():  # type: ignore
            for t in texts:
                inputs=self.tokenizer(t,return_tensors="pt",truncation=True,max_length=512).to(self.device)
                out=self.model(**inputs).last_hidden_state.mean(dim=1).cpu().squeeze(0)
                vecs.append(out)
        return vecs

# -----------------------
# Hierarchical detection
# -----------------------
def detect_clones_hierarchical(functions: List[Function], min_lines:int=MIN_FUNC_LINES,
                               embedder: Optional[CodeBERTEmbedder]=None, verbose: bool=False
                               ) -> List[Dict[str,Any]]:
    n = len(functions)
    results=[]

    matched=set()
    normalized = [normalize_identifiers(f.code,f.ext) for f in functions]
    struct_sig = [structural_signature_agnostic(f.code) for f in functions]
    embed_vecs={}
    if embedder and embedder.available:
        texts_to_embed = []
        for f in functions:
            sig = structural_signature_agnostic(f.code)
            # require a minimum number of structural tokens to embed
            if len(sig.split()) < MIN_TOKENS_FOR_EMBED:
                texts_to_embed.append("")   # keep placeholder to maintain indexing
            else:
                texts_to_embed.append(sig)
        vecs = embedder.embed_batch(texts_to_embed)
        # keep only valid (non-empty) embeddings, but preserve mapping from index->vec
        embed_vecs = {}
        for i, txt in enumerate(texts_to_embed):
            if txt.strip() and vecs[i] is not None:
                embed_vecs[i] = vecs[i]



    def mark_pair(i,j,ctype,score,metrics):
        matched.add(frozenset({i,j}))
        results.append({
            "group_id":len(results)+1,
            "type":ctype,
            "score":round(score,3),
            "functions":[
                {"name":functions[i].name,"file":functions[i].file_path,"lines":f"{functions[i].start_line}-{functions[i].end_line}"},
                {"name":functions[j].name,"file":functions[j].file_path,"lines":f"{functions[j].start_line}-{functions[j].end_line}"}
            ],
            "metrics":{k:round(v,3) for k,v in metrics.items()}
        })

    for i in range(n):
        f1 = functions[i]
        for j in range(i+1,n):
            f2 = functions[j]
            if len(f1.code.splitlines())<min_lines or len(f2.code.splitlines())<min_lines:
                continue
            if any({i,j} <= pair for pair in matched): continue

            # Type-1
            # Remove function name from signature before doing exact stripped comparison,
            # so identical names don't create false positives.
            code1_for_t1 = remove_signature_name(f1.code, f1.ext, f1.name)
            code2_for_t1 = remove_signature_name(f2.code, f2.ext, f2.name)
            code1_stripped = strip_comments_whitespace_exact(code1_for_t1, f1.ext)
            code2_stripped = strip_comments_whitespace_exact(code2_for_t1, f2.ext)
            t1 = seq_similarity(code1_stripped, code2_stripped)
            if t1 >= TYPE1_THRESH:
                mark_pair(i, j, "Type-1", t1, {"type1": t1})
                if verbose:
                    print(f"[PAIR] {i}-{j} -- Classified as Type-1 (exact).")
                continue

            # Type-2
            # New --- strict Type-2 (only identifier renames allowed)
            if normalized[i] == normalized[j]:
                # perfect match after identifier normalization -> strict Type-2
                mark_pair(i, j, "Type-2", 1.0, {"type2": 1.0})
                if verbose: print(f"[PAIR] {i}-{j} -- Classified as Type-2 (strict).")
                continue


            # Type-3 (token-level on structural signature)
            t3 = token_seq_similarity(struct_sig[i], struct_sig[j])
            if t3 >= TYPE3_THRESH:
                mark_pair(i, j, "Type-3", t3, {"type3": t3})
                if verbose: print(f"[PAIR] {i}-{j} -- Classified as Type-3.")
                continue

                        # Type-4 (embeddings), with strong gating + diagnostics
            if i in embed_vecs and j in embed_vecs:
                # skip embeddings for tiny structural signatures
                sig_i_len = len(struct_sig[i].split())
                sig_j_len = len(struct_sig[j].split())
                if sig_i_len < MIN_TOKENS_FOR_EMBED or sig_j_len < MIN_TOKENS_FOR_EMBED:
                    if verbose:
                        print(f"[SKIP-EMBED-SIZE] Pair {i}-{j} ({f1.name} vs {f2.name}) sig_lens=({sig_i_len},{sig_j_len}) < MIN_TOKENS_FOR_EMBED={MIN_TOKENS_FOR_EMBED}")
                else:
                    # require minimal structural similarity before embedding counts
                    if t3 < MIN_STRUCT_FOR_EMBED:
                        if verbose:
                            t4_tmp = cosine_sim_vec(embed_vecs[i], embed_vecs[j])
                            print(f"[SKIP-EMBED-STRUCT] Pair {i}-{j} ({f1.name} vs {f2.name}) -> t3={t3:.4f} < MIN_STRUCT_FOR_EMBED={MIN_STRUCT_FOR_EMBED}, t4={t4_tmp:.4f}")
                    else:
                        t4 = cosine_sim_vec(embed_vecs[i], embed_vecs[j])
                        if verbose:
                            print(f"[EMBED-CONSIDER] Pair {i}-{j} ({f1.name} vs {f2.name}) -> t1={t1:.4f}, t2={seq_similarity(normalized[i],normalized[j]):.4f}, t3={t3:.4f}, t4={t4:.4f}")
                        if t4 >= TYPE4_THRESH:
                            if t3 + CLOSE_DELTA >= t4:
                                mark_pair(i, j, "Type-3", t3, {"type3": t3, "type4": t4})
                                if verbose: print(f"[PAIR] {i}-{j} -- Classified as Type-3 (preferred over Type-4).")
                                continue
                            else:
                                mark_pair(i, j, "Type-4", t4, {"type4": t4})
                                if verbose: print(f"[PAIR] {i}-{j} -- Classified as Type-4 (embed high).")
                                continue





    return results

# -----------------------
# Export JSON
# -----------------------
def export_results(groups: List[Dict[str,Any]], outpath:str="dashboard/results/clone_results.json"):
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    with open(outpath,"w",encoding="utf-8") as fh:
        json.dump(groups,fh,indent=2)
    print(f"Exported clone results → {outpath}")

# -----------------------
# CLI
# -----------------------
def parse_args():
    p = argparse.ArgumentParser(description="Hierarchical 4-type clone detector")
    p.add_argument("--src",default="test_code",help="Source directory")
    p.add_argument("--files",nargs="+",help="Specific files to scan")
    p.add_argument("--embed",action="store_true",help="Enable Type-4 embeddings")
    p.add_argument("--min-lines",type=int,default=MIN_FUNC_LINES)
    p.add_argument("--verbose",action="store_true")
    return p.parse_args()

def gather_files_from_src(src: str) -> List[str]:
    out=[]
    for root,_,names in os.walk(src):
        for n in names:
            if n.endswith((".py",".c",".java")):
                out.append(os.path.join(root,n))
    return out

def main():
    args = parse_args()
    files = args.files if args.files else gather_files_from_src(args.src)
    if not files: 
        print("No files found."); return
    all_funcs=[]
    for f in files:
        try: all_funcs.extend(extract_functions_from_file(f))
        except Exception as e:
            if args.verbose: print(f"Failed to parse {f}: {e}")
    if args.verbose:
        print(f"Extracted {len(all_funcs)} functions from {len(files)} files.")

    embedder = CodeBERTEmbedder() if args.embed else None
    if embedder and not embedder.available:
        print("CodeBERT not available; skipping Type-4.")
        embedder=None
    elif embedder and args.verbose:
        print("Embedder loaded.")

    groups = detect_clones_hierarchical(all_funcs,min_lines=args.min_lines,embedder=embedder,verbose=args.verbose)

    for g in groups:
        print(f"[CLONE GROUP #{g['group_id']} — {g['type']} — Score: {g['score']:.3f}]")
        for fn in g["functions"]:
            print(f"  • {fn['name']} ({fn['file']}:{fn['lines']})")

    export_results(groups)

if __name__=="__main__":
    main()
