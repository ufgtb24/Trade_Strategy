def brief(b):
    s='他的原话:\n'+'\n'.join('- '+q.replace('\n','\n  ') for q in b['quotes'])
    if b['summary']: s+='\n\n记下时的概括:'+b['summary']
    if b['context']: s+='\n\n当时的情况:'+b['context'].replace('(mine)','')
    return s
