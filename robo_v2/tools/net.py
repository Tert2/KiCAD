import sys,re
def parse(s):
    st=[[]]
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"|([()])|([^\s()"]+)',s):
        if m[2]=='(':st.append([])
        elif m[2]==')':x=st.pop();st[-1].append(x)
        else:st[-1].append(m[1] if m[1] is not None else m[3])
    return st[0][0]
def g(x,k):return [y for y in x if isinstance(y,list) and y and y[0]==k]
def v(x,k):
    r=g(x,k);return r[0][1] if r and len(r[0])>1 else ''
if __name__=='__main__':
    r=parse(open(sys.argv[1]).read())
    print('## COMPONENTS')
    for c in g(g(r,'components')[0],'comp'):
        l=g(c,'libsource')[0];print(v(c,'ref'),'|',v(c,'value'),'|',v(c,'footprint'),'|',v(l,'lib')+':'+v(l,'part'))
    print('## NETS')
    for n in g(g(r,'nets')[0],'net'):
        print(v(n,'name'),':',' '.join(v(q,'ref')+'.'+v(q,'pin') for q in g(n,'node')))
