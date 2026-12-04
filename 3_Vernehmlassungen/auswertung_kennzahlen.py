"""Kennzahlen der Vernehmlassungsanalyse für Kapitel 3.3 aus ergebnisse.csv."""
import os
import pandas as pd, numpy as np, sys
DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final_daten", "3_Vernehmlassungen"))
if not os.path.isdir(DATEN):  # nur das Repository vorhanden: Ordner daten/ im Repository
    DATEN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "daten", "3_Vernehmlassungen"))
E=pd.read_csv(os.path.join(DATEN, "llm_pipeline", "ergebnisse.csv"))
TYP={"Sunrise":"Konkurrenten","Salt":"Konkurrenten","BLS":"Konkurrenten","KEP&Mail":"Konkurrenten",
 "economiesuisse":"Wirtschaftsverbände","SGV":"Wirtschaftsverbände","Arbeitgeberverband":"Wirtschaftsverbände",
 "Bauernverband":"Wirtschaftsverbände","Bankiervereinigung":"Wirtschaftsverbände",
 "SGB":"Arbeitnehmerverbände","KV Schweiz":"Arbeitnehmerverbände","Travail.Suisse":"Arbeitnehmerverbände"}
E['typ']=np.where(E.gruppe=='Bund','Bundesbetriebe',E.akteur.map(TYP))
E['alt']=E.akteur.isin(['economiesuisse','SGV','Sunrise','Salt','BLS'])|(E.gruppe=='Bund')
print('Fälle', len(E), E.groupby('gruppe').size().to_dict(), 'Hand', (E.code_quelle=='Hand').sum())
print(E[E.gruppe=='Vergleich'].akteur.value_counts().to_dict())
st=E[E.teilnahme=='eigene_stellungnahme']
print('Stellungnahmen', st.groupby('typ').size().to_dict())
print('Stellungnahmen je Akteur', st[st.gruppe=='Vergleich'].akteur.value_counts().to_dict())
ex=st[(st.absender_typ=='Bundesrat/Verwaltung') & st.abweichung_eigner.notna()].copy()
ex['abl']=(ex.position_haupt=='ablehnung').astype(float)
ex['zust']=(ex.abweichung_stufe==0).astype(float)
ex['aend']=(ex.abweichung_stufe==1).astype(float)
ex['vorb']=(ex.position_haupt=='grundlegende_vorbehalte').astype(float)
def tab(d,by):
    g=d.groupby(by)
    return pd.DataFrame({'n':g.size(),'zust':g.zust.mean(),'aend':g.aend.mean(),'vorb':g.vorb.mean(),'abl':g.abl.mean(),
        'eng':g.abweichung_eigner.mean(),'weit':g.abweichung_eigner_weit.mean(),'mit_b':g.abweichung_eigner_mit_b.mean(),'stufe':g.abweichung_stufe.mean()}).round(3)
print('\n=== nach Typ (neu)'); print(tab(ex,'typ'))
print('\n=== alte Gruppen (Kontrolle)'); a=ex[ex.alt].copy(); a['g']=np.where(a.gruppe=='Bund','Bund',np.where(a.akteur.isin(['economiesuisse','SGV']),'Verb2','Konk')); print(tab(a,'g'))
print('\n=== Vergleich alle zusammen'); v=ex.copy(); v['g']=np.where(v.gruppe=='Bund','Bund','Vergleich'); print(tab(v,'g'))
print('\n=== Verbände alle 8'); vv=ex[ex.typ.isin(['Wirtschaftsverbände','Arbeitnehmerverbände'])]; print(tab(vv.assign(x='alle 8'),'x'))
print('\n=== je Vergleichsakteur'); print(tab(ex[ex.gruppe=='Vergleich'],'akteur').sort_values('n',ascending=False))
# Bund: Anteil mit Vorbehalt nur b
b=ex[ex.gruppe=='Bund']
print('\nBund: Vorbehalte nur b (zählen als Änderung):', ((b.position_gesamt=='grundlegende_vorbehalte')&(b.position_haupt=='zustimmung_mit_aenderungen')).mean().round(3))
# modell-only
for name,d in [('Bund',ex[ex.gruppe=='Bund']),('Vergleich',ex[ex.gruppe=='Vergleich'])]:
    pass
pd.set_option('display.width',250); pd.set_option('display.max_columns',20)
print('\n=== nach Typ, alle Spalten'); print(tab(ex,'typ').to_string())
# Modell allein (ohne Handcodes): LLM-Position + LLM-Kriterien
import re
def haupt(pos,krit):
    t=set(str(krit).split('; '))-{'','nan'}
    if pos=='grundlegende_vorbehalte' and t and t<= {'b_kerngeschaeft','d_keines'}: return 'zustimmung_mit_aenderungen'
    return pos
ST={'zustimmung':0,'zustimmung_mit_aenderungen':1,'grundlegende_vorbehalte':2,'ablehnung':3}
m=E[(E.teilnahme_llm=='eigene_stellungnahme')&(E.absender_typ=='Bundesrat/Verwaltung')].copy()
m['st']=[ST.get(haupt(p,k)) for p,k in zip(m.position_llm,m.kriterien_llm)]
m=m[m.st.notna()]
print('\n=== nur Modell: eng inkl. Vorbehalte'); print(m.groupby('typ').apply(lambda d: pd.Series({'n':len(d),'eng':(d.st>=2).mean().round(3),'abl':(d.st==3).mean().round(3)})))
mv=m.assign(g=np.where(m.gruppe=='Bund','Bund','Verbände 8'))
mv=mv[(mv.gruppe=='Bund')|mv.typ.isin(['Wirtschaftsverbände','Arbeitnehmerverbände'])]
print(mv.groupby('g').apply(lambda d: pd.Series({'n':len(d),'eng':(d.st>=2).mean().round(3)})))
# Paare: Bundesbetrieb vs jeder Vergleichsakteur, >=10 gemeinsame Vorlagen
pos=ex.pivot_table(index='consultation_identifier',columns='akteur',values='abweichung_stufe',aggfunc='first')
BUND=sorted(ex[ex.gruppe=='Bund'].akteur.unique()); VERG=sorted(ex[ex.gruppe=='Vergleich'].akteur.unique())
PAARE={"Swisscom":["Sunrise","Salt"],"SBB":["BLS"]}
rows=[]
for bb in BUND:
    for g in VERG:
        if g in TYP and TYP[g]=='Konkurrenten' and g not in PAARE.get(bb,[]): continue
        p=pos[[bb,g]].dropna()
        if len(p)>=10: rows.append(dict(b=bb,v=g,typ=TYP[g],n=len(p),sb=p[bb].mean().round(2),sv=p[g].mean().round(2)))
P=pd.DataFrame(rows); P['bund_weniger']=P.sb<P.sv; P['gleich']=P.sb==P.sv
print('\n=== Paare'); print(P.to_string())
print('Paare total',len(P),'Bund weniger',P.bund_weniger.sum(),'gleich',P.gleich.sum())
print(P.groupby('typ').agg(n=('b','size'),weniger=('bund_weniger','sum'),gleich=('gleich','sum')))
alt=P[P.v.isin(['economiesuisse','SGV','Sunrise','Salt','BLS'])]; print('alt',len(alt),alt.bund_weniger.sum())
# Jahre, parl. Kommissionen, Bund unverändert?
b=ex[ex.gruppe=='Bund']; print('\nBund nach Jahr', b.groupby('jahr').abweichung_eigner.mean().round(2).to_dict())
pk=st[(st.gruppe=='Bund')&(st.absender_typ!='Bundesrat/Verwaltung')]; print('Parl Bund', len(pk[pk.abweichung_stufe.notna()|pk.position_haupt.notna()]), (pk.position_haupt=='ablehnung').sum())
print('Bund direkt/indirekt', b.groupby('betroffenheit').abweichung_eigner.mean().round(3).to_dict(), 'eigner', b.groupby('eigner_eroeffnet').abweichung_eigner.mean().round(3).to_dict())
print('Bund Interesse', b.groupby('interessenbereich').abweichung_eigner.mean().round(3).to_dict())
# Verbände: direkt betroffen?
vv=ex[ex.gruppe=='Vergleich']; print('Vergleich betroffenheit', vv.groupby(['typ','betroffenheit']).abweichung_eigner.agg(['mean','size']).round(3))
