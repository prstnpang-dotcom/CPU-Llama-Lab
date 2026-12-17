def generated_tokens(first,step,eos,limit):
    """EOS is never emitted; at most limit-1 decode callbacks follow the first token."""
    token=first
    for i in range(limit):
        if token==eos:return
        yield token
        if i+1<limit:token=step(token)

def complete_text(decoded,previous):
    """Retain last complete Unicode rendering when decoder holds a partial byte tail."""
    return previous if decoded.endswith('\ufffd') else decoded
