"""The rickroll: a pixel music video of the chorus, and little dancing Ricks on the round display.

Shown while a clip with "rickroll" in its name plays (see speaker.py). The pictures are stored in VIDEO at the end.
"""
import base64
import math
import zlib

VIDEO_ROWS, VIDEO_COLS, VIDEO_FPS = 24, 48, 24
BEATS_PER_SECOND = 113.46 / 60   # tempo of the song
HEAD_START = 0.5         # seconds the sound has typically been playing when we notice it
SCROLL_FPS, SCROLL_SPEED = 24, -12  # the title moves one pixel every 2 frames

LETTERS = {
    "A": ["###", "#.#", "###", "#.#", "#.#"],
    "E": ["###", "#..", "##.", "#..", "###"],
    "G": ["###", "#..", "#.#", "#.#", "###"],
    "I": ["#", "#", "#", "#", "#"],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#"],
    "O": ["###", "#.#", "#.#", "#.#", "###"],
    "P": ["###", "#.#", "###", "#..", "#.."],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"],
    "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    "Y": ["#.#", "#.#", "###", ".#.", ".#."],
    " ": [".", ".", ".", ".", "."],
}
LINES = [("NEVER GONNA", (255, 230, 80)), ("GIVE YOU UP", (255, 255, 255))]
SKY = [(30, 40, 100), (60, 70, 170), (110, 80, 170), (150, 90, 160)]

DANCER_COLORS = {"H": (190, 80, 25), "S": (255, 190, 145), "B": (235, 210, 160), "K": (10, 8, 14), "W": (240, 240, 240)}
DANCER = [["..HHHH.",
           "..HSS..",
           "..SSS..",
           ".BBKBB.",
           "B.BKB.B",
           "S.BKB.S",
           "..BBB..",
           "..K.K..",
           ".WW.WW."],
          ["..HHHH.",
           "S.HSS..",
           "B.SSS..",
           ".BBKBB.",
           "..BKB.B",
           "..BKB.S",
           "..BBBB.",
           "..K..K.",
           ".WW..WW"]]
MOVES = [(0, 1), (1, 1), (0, -1), (1, -1)]  # one per beat: (picture, 1 or -1 = mirrored)


def text_columns(text):
    """The text as a list of columns, each a list of 5 booleans."""
    columns = []
    for letter in text:
        columns += [[c == "#" for c in column] for column in zip(*LETTERS[letter])] + [[False] * 5]
    return columns[:-1]


TITLE = [(text_columns(line), color) for line, color in LINES]


def unpack(packed):
    """Return (colors, frames); each frame is VIDEO_ROWS * VIDEO_COLS color numbers."""
    raw = zlib.decompress(base64.b85decode("".join(packed.split())))
    colors = [tuple(raw[i:i + 3]) for i in range(0, 768, 3)]
    size = VIDEO_ROWS * VIDEO_COLS
    frames, last = [], bytes(size)
    for start in range(768, len(raw), size):  # stored as the difference to the frame before
        last = bytes(a ^ b for a, b in zip(last, raw[start:start + size]))
        frames.append(last)
    return colors, frames


class RickrollScreen:
    """The video on the square display, the title with a dancer after each line on any other."""

    def __init__(self, rows, cols):
        self.rows, self.cols = rows, cols

    def render(self, t, into):
        """Frame at `into` seconds after the sound was noticed; starts over if the sound is longer."""
        into = (into + HEAD_START) % (len(FRAMES) / VIDEO_FPS)
        if (self.rows, self.cols) == (VIDEO_ROWS, VIDEO_COLS):
            frame = FRAMES[min(len(FRAMES) - 1, int(into * VIDEO_FPS))]
            return [[COLORS[i] for i in frame[start:start + VIDEO_COLS]] for start in range(0, len(frame), VIDEO_COLS)]
        return self.title(t, into)

    def title(self, t, into):
        def sky(x, y):
            wave = math.sin(2 * math.pi * (2 * x / self.cols + t / 9)) + math.sin(2 * math.pi * (3 * x / self.cols - t / 13) + y * 0.4)
            return SKY[min(len(SKY) - 1, int((wave + 2) / 4 * len(SKY)))]

        frame = [[sky(x, y) for x in range(self.cols)] for y in range(self.rows)]
        # Position from the frame number like the scrolling text, so it moves in even steps.
        shift = math.floor(round(t * SCROLL_FPS) * SCROLL_SPEED / SCROLL_FPS)
        beat = int(into * BEATS_PER_SECOND)
        top, width = (self.rows - 5) // 2, len(DANCER[0][0])
        gap = (self.cols - sum(len(columns) for columns, _ in TITLE)) // len(TITLE)

        def put(x, y, color):
            if 0 <= y < self.rows:
                frame[y][x % self.cols] = color

        x = shift
        for number, (columns, color) in enumerate(TITLE):
            for i, column in enumerate(columns):
                for y, lit in enumerate(column):
                    if lit:
                        put(x + i + 1, top + y + 1, SKY[0])  # shadow
                        put(x + i, top + y, color)
            x += len(columns)
            picture, step = MOVES[(beat + number) % len(MOVES)]
            for y, line in enumerate(DANCER[picture]):
                for i, c in enumerate(line[::step]):
                    if c != ".":
                        put(x + (gap - width) // 2 + i, (self.rows - len(DANCER[0])) // 2 + y, DANCER_COLORS[c])
            x += gap
        return frame


# 256 colors, then one color number per pixel and frame; compressed.
VIDEO = r"""
c-rl~ZEPIbnjUsqEw;oSQY1C4ZfY*oq-JVHcX)5>Qq;Yx8FDnEku)Nup~TUOb2V2QH8mos)`(gTIZaU_70m#f1p)^PCqX`tU=b&97Dlr9TEvd+
0E-KM1jags7sg%NiS5|9iGvF}-T;OX1pYTUAJw0%u6m#9I@ML(=aEE_?59qhsygSX_kGWK&-
w1V@4oy0{@Hi`@)!U5PyYB{{qw)~C%^h%fAvrQ!FRv<<X`{O&;Hdfzxb1X^7y-7?EUH=ef_Jy{h$Bxm;dM={^NiAcmKgZ`J=!8%Rl-
%|KZ>L<KO<}|Mub^{{7$j!$1B%|JvXAzy8|a`g4EyM}OuI{`Rl_;BWr-fAN3$XIFmlFaM7}{1@N-{CB?l`M>x7{^kGl|Nis;*<bt{fBBdH-Jkt
?|K;!gt^eZB{nbD7U;U;3<iGw4|Iy>${~Q1O_x}37_`SdSH-G=H|CQhUEC0{${`?nLetze>jo<slZ{GQD{{8><_kQ~qfA&xR{(t<Z{)d0(-
~OFH{agRzpZcx;VDsPopP&Ec|Nd`&^Otsa|EHJF|E;gK|6uK_pReA3a_8xv|Nd`2UjF>c{OTuv;gkF?zCZoj?>&F=@vlFh8oGY%)|E?(@7?*s=
_|i|`qJ;b_wI%K_gBY8-%1}o!VG#IpP=|y;*i3}AKO3I|Nn|Y-
R~!={0aW^IgTp==fvj|RsKYkf9vBz69R`mzIE<gm3~Eh_sQJHugK3{`FKw91#W$EXyO+CbLbrBpXQKs{y#rp?vq#KXRmxRSFL`v{ByT{AaO<fq
`sXyS1aGXs9RP3ty_~4vPAja+}xbapR42FIwTG_#Q9?qk|Dnnd~v`lHec1hiq{k-
Cgvt4)VFh0*th=^`xG2Gg}2|%@gMkC1;uWBGK!y7c>C?aTek+^e%t=BHGf3n?F#>G^>YJXHHveJKP({VHvet;3&lTI-
+XNTkigr66E=ThQ2xT^*EOqiHvfpk#X-
d%R6kv``RDfYQxX?1+U46nHSksS`|R6)k)zM%55C<eP~qDbAP+is@Ybz^{NKexoPV&&zo>o^#qiJ1RqyDzbIDt`l1Wwk#blL#Nd2VvN#3@rd|s
6U2ShXCi~|kjAGml+@oy>qWeNUc^(%+sUv~Oz!2!Si>%VS)p@ElG{n{>!0viO4es9X>^*<EEm!d2GUi}Y?if?(I<<q+Fixqkw?INo6vH2H0*hN
B_BToF0R_vRt${+DM&$8rSg&tbov|EE3N)Y=sg!}=lC*D1M71R^9Pfwb3Yu;0ZEOxq1AFj4m9>>~z=q?a7ejiCs>aL@uI($;64-
#olJz1*fTk9TtZu^pdyB~?fIMgb}$H#+f?za^jKf9~odi-FP8^vyfQv%hWwi-T@eoylOW&WoTTP~k9|L!3NbLBVSp(o>%{m-
eyAK3ru8_rU>TwYpo)RTpUQmN!_dCu^oXRs$&WKn@tt<SrN6~qrb&{BDPUhSvUI{&ocCtDZ}*Zpdr`E#4yZWd6hst+TSYFU=HN3eV~$Cj7PTfA
E^8q#^Ldc5;P^N;H6nRk>uL&2rGe%PcCn}O&_<INz~%hrdtTH7-}buulimICFXyJT5JUKq-usv1BBU7{wd`#yV8{ca$LQ!O^zKX>DFqb~Y8>|I
|+S%C7?p)Zgt{b{QTT_oxc6ae~EsZT{uT3JgYBTG)dT^gZWQ7)0lLAM}Kf65?E@th>7LACne{eGw>A5`sz584ohO}cAOcfhFnlg2EK0FVjTKQb
M{phxk6!*>P-2Hos`F*pA!RQm^roAi$T<K<puy!|f<D*jjFfR+~jiy8mRAm;EH|2g67C`$atA^uE>|16Sqcci&O^jm-pKw|8s0r<9FSCNDne=o
aROyP{bSH{0)%9+ae`@P^BwC3?I%c(w_L3T%<c%`*oIgY<aXZ(vA-
!?D^2Biqq1=FiKI|H2m!|LY$%m<=Zt=+E=3I5mNI=!OI|EbLn^ze|BzFDV(G!Pr@B{ToWAVlb$|IC7)DEGO8d*o(kIk;bb=RcDsG(+K>Mm}Nwb
5r@m`OmD2=RX@TcmJz3Hnp5lyZuwt$M2`xO*P#q(&OT2{+HsrO*j5&L&t99d*^?7m;Z@N`6K()N#SN)`NjJ3z2eVVlmBH9UHhl1Cy*gjM2#TWX
sUFudGNTt{jY&lC*CXIYvXY1k8U%EalOR`gXVT?<7Xe=@ncv1&BkkNv~iXlUKegwP$H2qmXATW@Da}RInICE%L%i~J<z(O)du&=F4uF`LW}6ng
%-uPLdIFJZd3fSz>Lo#oGlis@Q)e)@|}OW+5Y&~zMfP!{#AQ}bzFbgJMJH=;jed{O`w+c$y-
*N6O0(BCoNClxI9J+HK_|f+wM_ALAO2KNBUs;BC03L%f;MP6MZ&_xc%ePp7|-2uPeX1K-
7~O9||WgHdTIv_5whYLx(j!+?;9O5r*#h&rZ>5hj{Wp(AV|8Zu`eVY9FBbth!ge54_w=(-kBg4V@oW^(TnruTMPnr~V>u-n`j-H=Azf&6}-
_JTvpzz#rOMe}ibxRKv~%j{x*V{{j&J=<+;5@n5W1H;kf5Sv4^FWAw-
9k3k&$ueLgv@xP4!W&AILHc*OSoq8w!4B1ik_|!i0%EX`b!HmE6+W5O4ggO4M(Ozn$S0jLNc)P*BD>hHh^c;U@@c26&X8heC1`&m@>?P0nhj!O
J&{`h+#h1v7AG#Oc=Vf2{x%qJRyY<4fS%Zio-uV}W#t=u#{EHUzpV9n_3&d*0JpZE605bU(aYp$0r;)RNbmyNkF#nXbnSa{w*dm#K+U($w1wE^
t)>YGQ4I*g&M05R(BDnrWv9kV#!d0^C6`S=pZZ@yK;f1P=(~y8lTz?~P*55FQCZfImSf956<h}ptPrc+S3hR&2N7$C*W&oM-FSGt?3-
rYLt4{h*n*pT7O4Pdk>eZ`kdD%E%1~J8|SIol=I@X_e65{~ZpLg2-6xx3f(vwfk`t!XEv;R)}!VvcUJ3e9d-
yy@qa}2^j7wkWnHc!#OATXHymod-F?7wVa{IB5ruc+c;m?xv`Kj?tIKu-SCRu!Vge`xXHkp@*X{+9u&SbEXk`WsYe-ha?B{v6EsmqYv+cniGct
v@5J6fx-i2eI)iHJ)zvKW&K~&OZ%u{JjFF{8JW44-
VCk0q6f%b@P9M!KYMv$#MVF!)~Ua!~7qsDq<s)YJqvTkY360cVjmggaf_vpZmQ#%BnBBq{&IGx69_;%^%qr{p~-
f@S&T3RL>_(m#)7K!u;pu2AQMoKWHKQ4;CGN>+Y|a`OgO3fPU}S_2>Kast7n<l5dgozid81P@ELYJO7J;;h#o+OZB<gs(jD*kJ*2)%g}}Sr(x+
3;I|cAOdltEskNZ2I`OgmQ)ZE;KYK6e^NBbAlh)$nz`yBMpDg^OjQALY=6_Y+@0cTI(e=bqU%b};Y0{|!mWO-iy8oc}YXDt;!{t45+nesa{)X$
vH@zIlK-
b^sxaVc!&vB1G`_Lafc$Y8|v|8tcY1n_z!ToYQ!RmhZ$lbnb3_s)h4;I1w2YG#f^~aW%x$|YB&pm<wI!b%<4}I$ooVW2#y|c0(mzvEWD@-
?avz7bB@Z~h1^`D!v->J~K{<F#cibpi3yY?Rp)&A+={uc#s|BHgh<u>hqVe3hp_rJjEW=66M6xy4Ac#cN%zyFs-
6o^2eZ~w1M6!af`TNr=Jz`(%3Acp=I?FDb_pKi5(ycd{v^}qJnKW6_ygIFW%_)k0WXHxvfZU4a{9RDfqkN*T5)5YS?Sh9xMf3O+7zW-nyNc#_#
b?-kI_V`zr@M(@UjK5n{^UCjjf@b{7z}P<sXnOT-
o!z0{ZLI{NGXKZ1n2yf>aWJo%U)as_e;S4Cw%5%^=l>MV{2zl5f$bOnny+)9^Pia}zO7Sc{&O8}LPlQf=RZ3*#mS`o#nFejy&zEWz6QDfH7dfc
qsdWrLEvuvQ(mv~rRZ;MZOO0pXBB?!g)qt%HrF{8R4CV`Z`pB&3*w{A3w05QB)h$t<bQ7Shmzaacyxq&U#ZlQjSbms?#j>Z*4d;<wjj#LO|d7L
w=$Vmo^$_ee4KyBvB}<B7bmYPpI?;V=W<gU8@W@tTsqCYuZ<J@yIgK>kG+?Z{DB7k0;kW;e)ZK)MkXfSdylKhSU>-
6V&cV%7w6u~ae5tJ+~(x!s;JWIXLDy?fBkB?ywTsEdtKmLj?K+nQ~McRU0qvSJ9+Zt`yAHZ<sz@g_(=tRr#3g6!ZWL@!Xte{;DZmWy&~t2jlH4
pHOFRC_g%d&AS*CtNj`h+wb$g&uWt)9^Ir(OBVbupQScLq!wLC|uLPR-vW)HT3s|fm`9~%vC*?1`FVEe`e=4CqUSyI#^aJ@5Z+nLiAO7Nt#_H@
ysOyvbqBZb+`P1Ow1<rr)prJy~B*q2>PTKrIbvI@4hgVis>iKVNZN2r@*4UtE`ES|$hw|vR1_zgTIsEf_KEK1Szy7r<|Me<g9R2#>;28fsCp5a
~Cr+GL7#kCe6Ak5`7#tJjpJ<#vuUd!QMzZYc)kNazRj1D!kk7Nc{F0}tPwlTp^^t#BGD$vUltbzd0G;c4-7heM0PsG@e-
q?S`m2^@o{TH9v95hm3J{<^{-AYT!Rw|Gb}zJUwiSPV`~j;EH-1Lre8JPxrdJz;g6OGF<QCw-
ZJ*H|YeZ9~9~pbVK$rfQTM!^h<`x9(P#G8)82vFY(C&(vB}NSl3_77bBA4LQ?c3x7L=f72aldAauABR8VEiwG{c5tbw7I!-imW7~qf1NWb-JEN
v06F>$W?NbEkN>?(`CGw__GU4{Mn#=^|`%t>J%%NMS3bpP1sWT)KWv9rYlytTy3tOqE~2@8)IcIJ`2DBr%oZ4JZ@ygAol8vBZ?bfB$bjZo!VTY
88b`5QYy1k3riG%SY2gHTzoj6s3)AC%K>U~{Z)Rz6jeOg^z;+<&Z&100Xo5EW=wA~?wWxf`B~!PaB69ZHWg@eNi9;bzC@e~#Em8Kb$y*AZ>y`T
Q&Qfz!$vB;Tv)olB+Q@NG|hU#mc|iVX@kw2;_5R4=+*43X;z&Ppx&GRoQ?VORhlE#up!Pwl=8#niaHNbg_Ss;Hf?%!DW~L$EN^o6+EckD;!+N(
{%mTAT7UK53|+HkX$mw_{X%jWoxTkc5zYTX<;v2_HwapOY}FypgH}s!-
5y1<F!%w~tc@vYTnV{y=jHCJ|L25jS3b2wU5jdbNkqC%y+h@nI3;YWnI-
B{PeOQ3vDqcy8GP`;2h>^R>iu};Omrd&+VBIA|9z1EHpu@Gs8>G(`A0#1wo3%a-
wbH_QK!lxvQ5sHKc%cOh|lGUt$Ng`lJ><bQ(ii?^kfxSJnz)Z26S^y&3^S2ReR)@B`B-q%o(z}nen5b@gtB=-
rf0V!+$+u{UqzY#gvF_{**zzl5$1C{pt}*OLR3UOa7B5h@32KY>)+rOT+BaSM;)l{D2dqme?9XKc>h3GWruN^b1ckcYja%wS~MCXtjy$=~30mm
6+e?b-?{PeWS?FJGE~q>N7P{QHUi*QlD9wf5EFG*5M-CK1?jl1_}@)KM#)?(J+Xx^i(Y$4-
06$A_t=l{}J^^F5Ka13Lu!P*Q?c4s{JMoc=Ck%U#lbw?$lECa!587col*UOyrdQ)EcBe>|sx}>2Sh82JK_B!SYcHkx}$VEC4i`l&c`R(HExn*-
NhcDTeXg3^`ACkZLp8!(SW10b6xHL*0niSJDK6Y#=T|XnG1!g&saMP2C`p`lFV9ZqOhXJ!wvd7^RM=uU7SnDk$8V866!31t<wFCb9~yWVE_UDS
t@`koe*ya34tDOG=LvAA$f?;>l|qkQ??8mZAHmhZyLD*au815RJaT*gn5&l)_)FQ!G;dwS&os{;W#>i>^P?|6<r;YC;s<?4RZ-KVNw%T(jP+6N
Bh$(g9lo+%O?N4*^F^E)0JkP@oqt_}>>%Xw}C5ijV$?zw|!4P<6kc(<~7kovCWP1=?0l_*1X0V*FbC+2vBE8d5GcHda0KhmF;*|0DdbRm8#)CJ
=Pt!UQ4>``M-s|4Oxi?%Ns!s1JkmM{J70w&~aU^y$;FF|2i?e1i@t5Gp_m)J`>36`)aoUp}=&oJ%-
Y5tJp0{!CB5Qzt+aoKW<#R3A!<ulZk$6#H4P(iww;KWilYDOSVJ4<9~s_rcz;89$)^^@7>*Lsg({^-qWpO?_-Vp-Rfm&JLtMa#J2m-
L|OAAA%27<1l<aiVDO9XcJqyVgX%$ehHc?%}z1OYkj8f0K{aH^M6Rwe@;{nS)xz>QR81<q0fOTKfd#c0N<-Yg^0#a#Ra1oKT3nP-Sy`O`|X)An
&Y)2{&D^o(eZjF{*DRI952D#Vq;5VRN*0M;n9YRg;v&Lxft)me4AnVv#`LHz*8&$OOJ`|<EID$RIvNUsj~3dfcb|qTLYSZC<G3f09`K6&QcX<N
mXfG=L{e}xDWE_&ewLse-!fv@~12*Kax*5!m@<?Q1qwDm)IKf(w{1SY>C(8Yiji^rEko${A^8pa$@crU4qbkO~)gmRD+c-
G;vlY>ekfM)B@@KzEz=5O%d#w97~CJ`u#Z(D<vE-
&Bn_d<Ks`JpNzlLat7i+WjoX<W&fNwaboJki5Yu~)q(x|0VUqY&hSQ7D)DA>?9AAh(w}|1lQLG_-go3DBO~h~>N7I(lhKO)xW5OiBFk7CRriaX
Idewb+LqxD!N0b__KL+~nY&-
p$2g{1WbwcD+H02Bef*kLte8JPe)ZM+ul~3NKk;Tl?N(mlzjz_G4?X;&ma7CzHuBl_p+kqZ4^2$8yxf%Jv*J_xg5;EjlP6v5AGtgG-
j2<mXY=#(ufOhM{|LUd_pB@xh_l@r(2s1s?SFad$qyC(uridq_2;PK|C*B81%m!$l?K^+=H@(|ue|y~)1UF$-
>B%1K{T)?oX9mG3suFuJXUD48pshrJKGNuR-
`L7T<<)M|CP`BXy6+d1b}s)&GZboh~p`6ayF_&QR7pu_gO`N=4pI%Xe}~hae33%LdJlD&*b{qfUD2vKyU3dIr(di^bGs9UVyyga2rkWpDA}&_!
`3!_fdM+E&u$+8v%+>rS?n2gN*fK5FZ~bo@RZwEcdkqaK#wI*QUuD7#IWvsu^U2$H2hAz`(%3*gpmau}3BTLz;?Z;y;1I#D97dIhT1>Ip+Z?x5
6Cgtq<7r94{-
e7mWvaK@ESA2jHvYS=I3`j{`RJJ`FSeMX7ys#=p$?yMY7D{2x7hGyliHK!fjP=06iG2s8iLz(5<$1X<W?4#tBUKcRo$zCxi<fJnBCk6Jym%^#}
q6D?#-M=<D&{-6Rxb-v0NJuJ}bV_^q~^!GC0d<oe_7FW@?9jg%@gV0g5{V(;!TY(zwd3T4zYN<q+n->uO2O!^J-
Bs7?y;x@fJtHVkg}+4%=hT(YP`-
gdn1HvwsK6`!T=Z!Ibqmnzoqr?f8eAj`kaig|gI^BFq4}XX*TQIJxP8_%p1wytcjW*GmHbmO!2DAK6jT8M=l_hE`9B8Tgf(*uNETnG`345P+q(
<`N5$|lQ+f;x3_7Jh1_n_>N%ski{Sz7g%h*2#J*PiatU>vw24rZ8Kb!p1kdO;<y;H~GuXgfJGwgZe0l_LtsVV=|8({uvGp5i4Fw;QWlplZN<Af
PQ`se?c@pl7f_}To+$NWQBeoX$UvrGWK7ny%CEEzH|{+D0W>j@?Q0?EgWSpMk`K>qhZ^{I9AGG+R+&9|&A_7zEfDtt(&O#Vgn@&@<+ZjdAE!LR
ebwj^5kUzKul1C9I!*Qxdy+x&85WTe4o`s&Le4!JAcSB?IZpss(NPN!={y~;80?ZEoL`l~kT&hzz1I^D=07T{O=`0?Z63R?5W6_Ux-
<mz}G>iMivf3e1ljrsZc$~WqNR;&L5d62+qg)?W4ef;sUGXft=h%>1D2Srt?{2wYzO-*I4UCW5g95b2ByVtH=%fHJZ9kzP@NgK1Xv*RCrI4-
`}I5s`~;q<Wzf7h=6tc{s`K7ZjteujUsaaJHRRjt3gKhsr=jxLUjEUqtJso*C+`N@@^96hSa-_M^u{$ON@^XF`gJP?r2t&ab84GC5LvW=0C*he
3I^vWwXU)5jT%0Y=ki?aNm{cQ5|>7V`VXCohpU-D0D^&eqBkQf{kP5+=Me{ucJ;2{5a#Qr7!l=J2NOs9A3>ZtPjMEQ&BZ!4nxOa5s+e^f#-
(yIJXMYMl8Dz+{ceD<=hudlJkW!1m^kkqIA=mzgApSQp4Lo>C~s2RRhYJeEj%OBKR`*OteJQ=b2ScczG{+{s`x>|tBF~9kHn)yY;?<n6Fa;&Ei
X8|fR15Z2v@8`X6B3s({Gax@79lk^Y<b%#rK0+g8*@y|y!yeP0BB&3F{{Za2biP~+4CugU{h6Qsn4bX;0Mpy836Ou1OkI}zw0Q@*iUVCCvdjk`
5Fp9lr1RG!#+UtZSEGUArw3awAM5ZIz4$A>_!ikBP^O#p22_5LE<nqQf0C*|3DqciNr18f+AJE}R(kmGAvp1+ya}FUT`#|kbX`n<EKq<f`wJu}
1<RU6`tP1aRtUTQzK0oo*7@TYpS_70mDU?zg(ip!blm1sO`uW5*Q`H~|CQG~LlM*;H71wE1ZWW8bNzWZ2=;eSfXaFWC<87Wwzr2_KzpE`@czh%
Gor1ES2YXhkB<tW0%RQr1x2R-73Cd;_=pe2*-L3efwFOyAMGyKpdX6~y`_)<mCJess8k~JcdLqmcwT#!HUU!dLlz)Q^_M*`$chP25fmWN-w_L_
=tqDiKmlSWF+OMl<#KvP!SWHz&j>?+&>-
|CrazGpAb}(}4@ka$Y0Jz%0N>XS>>IR46d<La#d5KrU4YOVl+Y+Z3=Tpg7Spn<&}qp2$t4olJ3CLCLl{N<iJAaqK>^wX1!xl#piLn_IZS|7k){
s_P=&vT7(hj7k<B7aqHGm33($GJg2mV(l|7>bYaP)O2Jr2tM&>8{cns91RULhg(lC6?1!x@<AW6+3eEkBnhY1h^1jw>50kT-
3%=Y>Vx`NO%ihmy93jul)<imnR#Tv>lVuILX^AD?P8*>55X%?U)CP4Ik?jG2Jat7p2fqW`<WzXH~XJ-Ke0u!JjDnJYophJpJej^<O`F%>@$owT
-5P6TpETHjt$DyM(4=C;ew5nNv_8<YuD?Zf#%FpzdMO3_yCo0e=C_u+S0ZJ%7AV8RhbWrh60|Eq<pKkb%-
obiCexm7u<unV>U}OY{3q+B3c<N@S+;>+3L{*?!1__X|Q1-YZMpPhQ0>nT8f=1!75RlCuM)|`C-
?9L{^2Dg4V6m4Uc$|EY`QYmopaFdXltTq*9uXkk94y(QsV2}A+mplOfB@|w0(7=e6oSZD0T3XD1fgZj_dM9)0S^rFcn&K53#vZY9@q=2Vx>WTr
O~0IV4Yk^BMuhOR&)d?7cBugBLryA0tCp~g9NBwMu3C>O_Kzuk~~HXLysy!p$gD(P*4(J4EhilqNxZF76MZF7<6zw{1kG*sOnR-e-bo9s5bZ&p
<%F?3s6q803|~Zpdunb3=*K}ssI&80+eSJ1A^K@eFzZZfrTMJh{wj{I)--
;1Bk9yXcAS7?VdITXiKjE4aHZ0rg?v#&rVO%1!xZvAPW^BsV1|ttS~-
J6CkxvDAfSMrqP5XKyRRef_h*?q|=Kdtf+ncphT>*!IS`zyW}9KD1#y!6_{AQm1AZ0Z_pJe_bulS3?TJkCHm#EWOB6(B*#vR7)^1H(FKUh2@nI
yZ~@vw1gKE$UIj#eh%MBo0FjgH5}-
x1i180D3i{r}A}ByWL}zJ)UqxkoUZM{c^HF#(8#U`^9Da+gKwBak6)=Hv$GD;ZCeQ$<BPP(GSWF(t4Jns1$s}EXta+g+kN^QOATB@*6d-
X1%Nhp+h+AZNT99B=#(;{b0Fg5jGz$>ti<moGCo0OK;1~B^EPhIrp!6b36pM)wvIO<qD7<zbYzy?kwm=_j0QAAoVL8kP<Gz;=Agcb@77!pn;tL
i7l7cl$j24L2S=^I87)^mh4+aG2xHLH|)B;+^1c*GXCk>i3iz-(a7zN{kRa_oPB<Mzyj6&<mMvZI`C>t38`ZCr6#K0)D5}-
XW2yM{?$YORX#xzlY3UVG0W3<W8qoB!g922ZW0u!u7<x?$!f`thXFs!cli!YF2Fwq+m32;qTVmP`RlEJo&00k>RMKMkb2~d$PK;!nP8F?ynp-
{91i0Kg^jGw>+OZikqRIrv&J~a%zD0AU0DnHAWCkL1VRoO|z*%31W)KLM#vQek(APRjVqOzFC0@QDnMa+mk5m9Bsk75EuUJ+6EFxWvQSQAu!pW
;(j0~%I77<t^xr{@)G{V@X6aRFk80AcHK%*qZ)p9(!Avf+z#6Ua6R*n1G)V&^e_;!TWy=nag&xE>Kc77nRexv`Ez8v*LL09lv-
F~kB=0!J1gt57T>KG-6d43<{IX6J$Og$eN{P`=>50hYfGmVX*8f6>T~>lLE{G-w1UKo`u?W&u?e5Spd0NG28pDxA#&9Sjj5n-
2&O=7ZTL#~X*DVgjis5V{Wn)fXEFw-D=sHCc@SbutE2U6G8YKtgtq70G5q8fvjzq-SC*f=eRW9he*hviWb)6-
agXHy}P3<_7q~%gdOFrSylGjat*6IIqbndLw<G3pEE3<O35IzZ`lfUI26f`j&tBb^yFwWGZxtm6AzJfaW0qqQ`)yDgs0{fh^u%%6t9DnykVJqY
Ka|7KN4zav-bH+XL~)ia?MLc5qRJp{YL7vNCD<Xo@myFA8m?N#$3@-
{D~}ssR+mVfau?Ai%Tz5==*p+Dt@|`ZGVRQGn>{am>n0Z0=K87Rd*jv130)poJ;{vM>SKW7-
Dd4;@ki{p6s_BIG08u~(U=RcLtl(}d7N>Jmj=GXGHT)`VMN$y?yogkOr>3P^zX0XgVOOOOC1GiCDDgws+`isV#`ibX?Qk!(tuG^hX-
3XHZj;f%}zll_Zn6d-UWkP;N~qJm0*AfHNHFfpt=Je-
Eo-$q78#Pu#B3HNc2L;KpA5MARC5G-(O!l7f>)`SC~V98`K<VAxdgH5ZL4mB6!%o%LaW?urt6^PM-Kr>Qz)W$!M0PP_H#F!5OqL0fR0;9f*;Jz
3re}vmWBa3Nd7%UrS`O)rzp(_GyfiBM$xGMAjxG1Zv3c!b4u<7Zni2slk<&0hnXx0`W;?{&Sd5cw+3_}Eng<t{2R)B=hRz%kv>ZLVVb?=K2iU6
%^79fB>j|_vIsl;@M0yG5)keCK!2@}pD4ui=ckldM2qYLKC0zyWSqyS+tAYiY!WmJF^){*|0%hA_lRSzo8Ym-
H6UkqOYv<Y7Bral2;pa4O8A;SVB`9(;83gt2@=!^jgiNJR1LxRvg_g<x9cp2Orei@1}VS%9PF#LFo*JO>_z8I(g<@{Jc>!1LwV**6pn()jSODz
gb7a)W$eK4SZNgu4hEg-AFbP5nX7sJQKJW{ZLY%qVD!xQCdIDzmh(OX@^@Da9vBDODvMghu2Nr0+Tp&t+hXv*dj1#5QJg7|h6$m-
8Q{Sgo#d(`_l!e_vIU&TjqF$Bm0bZ1cs9Mu3?viXn!)MM!wVOT)f-V&gsE&*awAb%F*&sZWG)#{%iJ^?!&-
kJdgOE2FxgaS8cY(CS<@3~>H9@`xr6`&j{K&yTPXcrWqUAh46A^ghb>V<ol009O^6!{Y%|Ku9RKfSuDsrUBknyk?gpiNMKHlrp$a!EwM0@{Ntp
jox*J(Vw4Bm>^rwg5c<J21Huq(OcN<%=Vh*XZTTBd9K9w*EEQBj_;;XdM)wbyR?om;kBGlNnin)Ecg2%&KiP7$87Jd`U!9fOPUj$YmGeGkQo$t
ze0cv61-|{h{g=Z2v@Y7%Uq>0b-
y4F;IXQC_qe`0Odgenqr8aFxGD|On?~kAwUci6b1^4)({P_)7PRuK7DIKY)#gl+?r7LJRm;;#3Cd>yO2JxJVW`ApoopZAOR9x65x-
5LEJ@{Uqm!zQNJGId;lS3qiPNW=}kr*giFSfQM0TJ3J@wNAb&jr>5tf&5WoY_qRBHzv8D?mXaoun0|f}cagd+D=!@F*5ag%ROGO{UU=YTmB|rX
>QMDONY!FOF-8`mQP|*8{3EVETApQfeHXuJ&!0IytRwo1jLimTk;tzuSKGelar*-el95wmz>4Isa!~CpfLD9_L-
39qfD}Vi70picx!^%emOEX`t280OELA?T$hGSA$)^muM0QDF&TR^bhf&z5qN~{G7<@bU7G+Lh?)E^^22I1j~X8t|R<)ebK4D#U}Q9=JJf@?y<0
;HL5V9+&K1Nk{~%M1(*3_>%1blWq={xL8x2u2+Sb)Ue%z`)3lk)JLAI$n0q+#gruHS@s%u-
GSI82O1+``<<Ry5&dn{DB#ep9e1>Z|UXFfP7Sb(8raJ_aZ?0<!2M*M{NEfie25k9c%yS=rVf%mJjydyoK@K0K5By1<emUc@pEN)2zr0f|j2_eJ
6nBM|T1kC?~r~o%)bxAm6f}`Oh;9>tCaJjDOt1_-}&zH!LV$V*-
^QusS0DBB8ba;`Wc${0lVs)Zc7NKu*>lK70tt4=g8OzAD2O)L>YCJ(&KLe}MIOk$#HsXDtTF4>wMrbl6d_Kc0u>r-
;fAVsETlC?8(5b&2WKpNI(%ntUq10NL;OdKzH%DW3k0uD=24&-!|%49U+PXl_IOaSF?R7u)X?5CO_FtUr#T{g<Kr9a?`w@-
?Qjqw=%3DAM0`=YK`a0*bx!^$?PuXstgcmj6j=>+ec_ih%s|7ZG{RgZ&YepG8=H7%V@K_WQDamg$!(ODFTy@;^P4{}oO7$%66|+x1u38DTBa*R
!(a$D+#*7oTzwke@=aT-4Wp7Zv{s@U$?#lB;`kzN|cu|0OS%oKFGDmA(8S+3cwdyi@I;$gRH`d-
>77{yfvT{=ASMrdNLUSdqQ}alQchzV9jdxq`_L8EIuL&46-
6=ATw_MK537$YrE_%pMa>KbJt`MRA?~gYM52d+P_^e+Tr~{K?M)P<|c&@*`ftME+T;z@4=Mv+n7UpNh3K1M+n_cX04W@yXj?NN<fFvxeoLhO`E
2=hbJBVUcI0CRy+Vbp9rnpNE@teopMGG`bEvSkWlx{A98O@!9-5TLsphKO+`K-LoF-QsoEZtL?wY{ImIfOUREkvx~_OU_R*O+j4aX<R7Gao05M
A^wyRD>j&F?a2%ZaoX^L1-
wSx%dD!^LfyPg)_kXYKK8S4o#U!8Ff@bZd(uw@D1=U^XyJ6Y#GYZPdafHu+#c*u?A&`HN&X@o75$Q`dKaKZF#PPy>uO1rs%4(LM0U<w|;00`g@
{_~lXC9RwvOL&Ze_4q9>~UjB{7*7|<TCZeLSY7x9|p+JdBrEo&zoxGoh(0Zs9+9Re(ov*g(^S8cQ9{lI05l{#pw!7ezwApAJqEE#an*3oJ`SA!
THRZrK*pVA0SooJtYsA{1huY{t@Iy$pZpxV&DrXSTtPW_knzx`Qvxw%g9eB<tL|Eev*3Shs((sNPZYiex}vV%X@pQpVUl+`f&LX)8x+TlOG1kk
LteU1Kz;+!|P!AFBrlfW@!EGkuOpg7_WMzL?MdW!26&dHPI<QL-CfM>1nP##p!8Gei$S_Tuv;C{7jD*r1Qm#@26ELujGg6w0=<QM6>)<tP`?aE
weqSd@)E5@#E}-p($U3{zZ#;Bf*rfA(2C|1;~$>RtL#X3A^fYIg<qB#~v4-
Cd&`Q<%f4k%07tG1^Is5+q10xX?kzp6SImm$`2?HZ)%pGb%ybmEo_%smM9iS7SoG*`ujM#M18dOJ4MIQx3($<BJ}`~@&)jRxSSjV<YYj|)c|zC
B}9Ib$qbUyfy>X{o)7t%qRNjY_I$TkVVc}Jh4o|UjQvP?SVZL~txtaTpz_lqI7YvKk&#3K7<Om)$a{Rpy~1+7wh;N@&KF|+2<K}+-
vuXyTmiA4X)X@)*=az2m=F1(Ri!XKZYe%de#DdzAI?`13q2R1*w34oTz!Veeh_Es&hR?oe2pxPj1-
HBB5M5fiU4Je{CLKGnAXs<KlvfWex}DOu^*cJ<bB3|ir~OI7a(BZUF5_81MkbSLWijR{Vo>!8OCBo!-+(3QKr1p_{wo1i%-
vue1#)FU&hz^(JnvA_#uycDfyWt$<J9k_QMKv`B@KP+F`K>O*<6boj&bwc~9^ci4%W@mtROZT<jyNl|53nOdNQJ>>n;ZiE+gKiG9ZD76av^3*<
+;^;3l8hmi-~nUEhTSF_{_$>qihXQ{1oeNoEEC{=zILHVihp;^yGaMm;8tG!?<^g}KGg)MKxkUxTrAH~-
UGV&7v=c{PxlpkP$va<zg{FJS;K<_Ogk>}HD;OjV5e(dGR$Qj_Ll^h<T%8xCd<j~S-<=c^CIg2mANIQn84SX5-30{6mQInq{C_hEO{1L;-
W%}}n>)^nb?He5j`TBe>#b4CMXL}GI3jH8{S2P6(U2nt4Pe<ivYRcvl<ws0<7R&um<wq<f&C11sH3P^`v8XNdlK_3ML!j?9q4)=>@^DfaOMPTx
X%RD)dQ5=)t+%m7mlH_^_(NQN9uCpvXW(1@<=X*m7cAD>C;`(B#d;g_8s&$9@}p9?$g7j(3u3WDU~On{;OqE#<%^Kz$DSobl^@$zTO|8lYFtg1
@iT1miK~<4ayeh?tj1P={H?d4(fG-Af$@XDkNgxN`6(*-nI*PMR+O$6(fk>G4-0J^x8;O-d){PP<-
s=I$kn$aMayKqiWDtV7e`FUTrYgwJ+32P{xVLD{J6^xU4qW|k{_})Gb>h_S4%g~Qk!R)A@T#t$$3yt-c-IFxx24pzK-o10cwRU-JIt9Vo|6MH1
H)<s3%6gw9C(6kI9e7I0aHp&oESeD$W$i{Nct=KNG$bQLpk0+(_m<(0Q>Z9a1wK65y2Qb<3BWpvKiQRZSL!`mkamF+2=)OOtWxY0?lMn8-
Lq<VU1%eTm2wKLC;+tr@2(*NdL>b*AD>5!Gj^>P*q(N9=JbjTxHxqf#!4axc{xqWnO!V9sN+Y~Iu^Ck*k`?7%Zy9R8Ge#3C2kVtQm`1PzG9H0+
~$lR?;A5*ep}{D@5kj}3uxHGs&K){Ij&y|;(U4_AjXB=cvAf%0Q-GB|DtKa3_na-
2SI<%#lx<#&Seldxy~P>X*<$q#wheL~0&eWlft_F^H_l~%bIII>g(cUjK%(8zl@`&>ZsgQa}sK<6u`JN6?oPU$J9HTj{2ei$Y{%KEWpiLsyRCW
ge=&wI>A#uqT|Zuyd*MMQoWvK9}hwrMO><kRPhuK@Xr{bZvfKkJ(1C#QX}L$P!-
ecEA#KSi~E<QDbRkuR~ypxTs>DnDxR8(s2)ZnJZU`H&xgf6}r;Iz*fXmsV3tt-
>Q;k($V?Uw(A&@}*IJ)}tjqd3&j6AoQ&Gw1M~8s<Sprm7ju~^Gx);e693c1Q(h|GQL2$nqaW}K<3P8a8p8ish<RWtyNopV!GC9<o4O|B|kZR^0
SU6ys!F_pEGBue6=O>6nUw6$tTZxE?8wb?}s|;+1Enz=sp(=@xCzc2;7vAfh)zPZGNwed_~Us$@-C>tY-N^`TFGNfh{Lg-
z$$zdam+m#t+NQ^h;-
oYW(=!=R)H)J4MJlnoxZ5QimriLtmIRmL8$^mmbRaivJGpk&~Y!DnC%h=>t%HB%i#^7rR%G8K?c^l&?G}KY6v!#c_~Nmmg)Ikmctf$nOLDSK3d
fG;6KKOMcch%TErIpH<EBvxmwL)%an|9(bRj%FhEO4|Mqfy_XrE`(jYBX8Ge&^=j2Zy+Isilhe-
0&n758n^jE#`1<5Wj=S$!XU+h8{+Ay55xauzA*+pvX@rHdbUuTY`>DtSI`l<0fAV^_*@5{*rd@vG9{b5gNPZY7KMa%~2Fef2Ph!5B+A{eJ!{lT
NJ3~KBe(qIz41JS9=F>Vk4)PNq{}57t25j+;J7E^wDXGnW9JPO9zt*b1c|Tc=^1~t~KVYbcF=UJ7iv5Gi&orhFP<^m@hc^E>$WMU$Ly$aZ^zJG
ZLV`fKUdcF(p7Vvv4~vle?5h60OAq~E^7Fu!AMD*_!7t!E*uN0@VW9jlP<|LFKS~}Bg8V*^55=I#<L=}5gN@QAgUr|JM$o(&aFbI%wbCs=n;?I
W?PBtvWJQNOJW%Bqrm^y8pz@<8KMa!}2Fecu<%hAQbUMu<f=H#DDmBqKk0&cqPQlQ#`T{74ZayR>H7khD2j#~C`GqUsEVdc2{xf9xv1@)D<dfx
RSIGleey%9~L8|;52jxfJm?9`XXa|n-
)E`KFd>t@2$a)7wOnwv}kdwV?rvdouV14d^e4sv3uV!F<1Nn!*r$#q^UdXR~ebD`3X=c#AE9LJ1z3NjoPcVM^jPhrq!{5_fekdMTgzO(U{-
arb9>!dMl40~m2KJW-)u+e|I_!V-)UDCYkJz|73`;W~MImDCt=MCH1A|^hzvl9<Xy)IGSbeVaSo_I0<8j^{eG1k8x0-
%#`F~PkG@1NXVwb~(KdR_9xpKhn?mqsrp`jsOtx*ZVE7|yhLmp9up!P|AU!Ps}Y7N;35~5mm;Z6K+bGg9^*4EZ?D=Yl(%1W(Ljr?!FP1dl!zJB
~Se&aa*$00A==2z?g?YFb_xOMB(Pd`0*@>2=>A_TQ0Ptw=-?YE!2^UlW~zw?g$^^;G2%JI7WPn;p&SI6J|_U6rZ-
#z$l6*q6*w(*AeA}{*c(1#yZ_;>EynVue+uHw#}&ux5P{%hdpcX#jJy?eHTBmCdpyZ7qw_S@nT1pksOe^-
9`6NLxM4<4k`_wLr=M?bo|yCut)7qPo5&;H{d|M(Wig9oQL|MNQv0}`k2><(_#@h@H$_~8#f=6@fE;?tKeDhv!<<@}2mZN9vzyO-ss>9lA7lMf
y&a=t3z@?}*%|7Q0wr@q*d{JFUgInwDx&VO5!o=$(Lh;yp^xw*OBKAZnyX!pvM3mlS{=KqQEFDT*_b=Z|FS9W(R{1>}duP$;Z;-
WfiQ4z1I!>(SvD)~cc!B3~Z8Q6#PJ_!B+agqZEb`I{tfqjsC1rom=RDQD_ZEs`xwcRyJydA<J+ac7)<+$@fJ-uz$^3Ow+!ms~4eBr^}+-
>|EI$KGlKHE`gwQV)5ZScVDt`Z=lSK8h-+d3;1#yN~$g<+GRw$FAC%a3;P@o{sv(Pp*nqdsVB_tVtj>p;8tw&rvAzPa1rIe-
h<_R&fz7qSgX!gdsUltIkwv9|m*0=L;;(`1&MH}+U$?XeKw<_5-pH2$N}t3VpB<}kI9D~&ksiys}mLhExr%x-
J+Dh%64YnVE;c)NkIuZ(@wQN0Su_UVrC!5+1L(1OqF>VxNvUiGeCRkddu<oE7;1_NVX8NKSH?W6mt8@)0xde!xM<?8@n6Elon8GkJr6*qbnF}(
_7$jj)J&W3V6%>EkzJqfk`Mz8c<cqE6sj9wXk(D;MhuUBCVc^SRZ-3q<zfg9jCZh-#O4Y1-
jK(i*G@{L|aMX!AOQks*UOg;|4r(XMw8>&ZA>m&FRz{9KZ8O~>#__0zT?eULD<r{{0-DbXM1ne=<6>k9cnBY$U^{MiK`b+?q(7>l&uW<t-
ZI6XiuV`sWPwJI425yvIrTS~q*qC7bRK2S38@Mk1S{<KmEKO9GW8C)g*X-*pVb1{N8$?$ZeA_-ouL9RA*&Ao<-
nC8d?ft|9YJ8erHI%QZJ`L)#ZPce5BrcR8dZSlu7Jj~^?Ncgk6ZxvQ%YB-
+>FS{Nb>0T}+XQ>Yt3Kyjst>I`HT9|POKrvzqiA16bBNyPm1}>j**>)Qdt+~R5{C1x>O;4ED!tv^A9SqGHpTX#)n~u@nE4M~V*8l+R~^@@n(gz
d5B0(M+j#lgXnnRBU43Z&V0*TY(W{7saYB14Mz5%G5NFRTX!XJQ+j#ki?L)e|4z`b(Um7L-
3FRC{uQb^{B`@3Oye{=QAAI?4fg)%1fovc2shIijk+gjxDxy85SJAh9g6Fqq`-
IR+dS0*0{$E|JSM~P5yy%kK!tN=N`4e)#Q`(l!I{4??<lm6jifl=}k8kn~HOhk7|Ep*8O3BZwuJXeoCO_@+1CSs1WnlD5-
+^ZTFU^i^(D^vJ*P}Qe>S?0<tWCaQG%WywSleR;8f{mz|Cipkxq(5i=#I%Z48g!Oa@FO~zTTjWJ(V<`rqmGM3U3t0=#^gE$L#-
QU|gucnxWbMOSA1`=3g0fyZD%V!w@dq?EhuZOOj&rDoW=t`+pg|GI|wYA2fQU?*Oy^m(i;p^uLT=Y0@jR|CiA#1EW_V>s93dv;UXTD+8lf9nmY
Z|CiA#1EW_V>y>X`%IyCI=v&0{akj(AR5N-KHN7(Xf9VxbV~-
ho%phL&SV;AXmX;X3!nsDT3}U7WzHJ|)S4OXlUKz9>IWYTw#aXXH(Fdbf2INO#_W$Z3y$Y}I8oe^mV*8l+S8>&=FrxrQuX@mwiI$dx*b<Fi#kw
gPz3M^z3FRC{ui|d|^q^ju`3#Y?eR}xK8GF6zZByUqmFDMR_W$Z3y)w|LB}T8jai|I9Lm0~B0}_p>eQ;R7gI#yP;U<2+#83^1g#54HhN4$~;`|
c=-)leve}m&t|3-~}gJYg!qJna1adGi{|5c9us~acypF{nZ)K9Mb^OCR1Z{(l&-u!%dg8wO(CI6J-
pO^f8&M!6b=fB7K?3Q5Px+VEnZT?k$b){0tq5QHaU)85H$I;IVX6)RF6PGx@zu|gC`Mf$4<%v3esU+7@E*6<(U9)lM&_bnr$yfD%{q+MJufP6!
h0iJvr}6&GiPGnI`9sz6Eyb^u-
*7(#ZK9rUIq<8`w_L%{(A+I`z4iQ}<a2PoYGa)GB?tfRd*3_3Ke&JYe!t)|>+<Ex#bWXD<uMLf{%aia3}1gOzx&>a6Y{f5m-
zj>RN~)#$!U)s*$2G#nmXWnuT{R2^s%ujU$Dj=9o*dHe@|@gD12|Hg70lA*nIKr3C`u^%X7T84`cP^UmB}H@E^70JHVTN;>3xjLt62hndXh=j8
X~XUo*EXI22(%wn<>ovNYF6C%>qfZxBa-0(1@Fb1A$Z+xy~Y`_N(-
Cy9`H>cq0?ng(s!Vo~d1QR~5R)(4+@k~7_+oAD*+eqD}A#Wzl;!!T;J`7fZ(Zov9b057%BmP}BI)(edWpK-s8`_-
=f(_01*bhYvBUWri6re1&?=K$!w&H-
>Aav=0FD?@dWd_;dR+v=1Ul+ooeZ0!4nRDP`EEn(Egiq0KcUS5{}42=B~U2Md+$4AnBv&=m(_D^{B&t;wVPbLKWM`QS*xBM@(Hro9!WB(Ym2PF
Q}gYjn!QHwv@m;FNH(<(AE3?DO~<6ruFym=;_vQRXeC%*WW8Gkou2iLHG(S38rI;PIWi1GF6n?W>u9yI^LBwz$54e{>rQM2F7Xn{d{S_mI;A8(
->v2M|z%F*Lja$+fvFIEKk%OL+O$hRw{%?e5+64kFd_{IRD8bImzUMo6YR@AKzkpnuveOWXAtZ}~#+CtRyYC~t?+U4i6X1;+z#0?<b(5P3@^QV
kH1p0W56=V>S86)Ta+}C^-ebalpW&V#o@h`&RAA?>%TCYQ8np|wG4fqH!{ES3(mY2Ep(_7|G)blSgna0nXey-
+URQ#{ZTqA$3>E{ZctUo1)uJSK7HqtD83el@HK@c};@#GEf2?V8U*RI(*NbN8`0AJM`+FNIV^%#0?q$&FOUzwIaFvt9_xt2fF>rV@TnwxXhA1Z
43U)l_;-W$(~7<ArFGtwP@)HGzjnmF_4n!fQs#RhA(&6=bLY}2P=)>V4e{~}Xu|BIe2)`R|+LDfu}qm$?6GIPSy%Mg#qs6YE0m|FZf-
F$?*xFJi3m;h+!^r{%K<(CZNuRqH6X~hm=B7iD<E<^1CQVZwiS}N8CQa%ndpC?d-
GX{{+pHTJZzR(A9yxP{EYqb+)Dq=E65uiGq$~0ZYkdwVMSMSfxb>ivh*0;!Xc%wW99l^$FPfF=pz5ZCu;<@kJQVVx&&Ovz_^~Y6by%Z?Z9M5k@
vCuSORCtR1^no1EQ2`)$`3)mO#{Thb|7b#~(4aXR*9xU37p(aRtL^}+DdoS#^$uy)hijGEK(I9LR|xa<ik!yz?I!=!plY6+K7AVEqkdk~9HBx~
`it)Vs~39j&azp5!yp`p0WV|%pN}PrHbUuP(Slh|%%H~&8>(Bu|49qz{(UkZ6`=T!{YG;ARdl^*v;L|<RAi@-uQv_tS~xvE_9{o#6BP*2I-
#n^)}Qam{Rj043$p*9rTq;b!DVJ68O<^K4;sWBkzG;IL^KVI{nPdKPujMBGEuXC;yr$3>>mSzpxrbR|A`b#{KudtVaC7WWiR<0|1u5TAZkd1tu
nOvKV9KbMN6;D_`5;m{I%1kPj4W6SbZY8$zrtTKSyi#L^J={AfkHJod0#rOOcxLzbFFMCHY@*Rv?rAWe`mPYMK8Yl)>b4bW<aI=D%b6pE7X&Q)
Zd`cY|)i{SC4H2DttYBrrr@Y{-{=q8(=a9|Hr;AdkcsaoYe3M8oo9);|moX8l8hu+Vz_=OA4Zv;K3C>VWdi`p*U(f!Y6}3-
ts#0^a|k2a{z?{)Gq3{$B=RnUl-
Q3A6u>K_Ez*TVP;d?4J(VKiW)`B3!Joe}eRPwC?}DZ0sL{U_glHG{m2=_)nDL&pkArRRk5Q2rqAMV9;%^Y=byGUSj|mgbHN<f#YA-
0LM`C{2$%+l9?}LV4x8jl>G-m`=^1A<)X&jVbDGQ8RehVRdCoC7)VPD3=AnGlS4!HF9#|}*HHaQaRr-Wpq`#iH}d6g?2_&O>gefopFjhDAU#yA
jXbE1t>|_90|E(&!9nqLD494Ye|g}bfTAB%IFL?@53<KN$_h^p3?8eoIe&$N^HmXPaU?JQ%109trP9-
<oPY7+<;w>zUlw0hhF7v{ycQQZ4qW8?VNpurqiff$ar)rk;L~f_1B%LV;NqG<1OL(`en6>I=7n=iPfriqRLNLdJ5a|Tko-%-
q8?96J3G??!}f>jOE#MwsPP95WIy`oqpU2N^UD*QpH<hkcHjxeJm<^*=jYcB98mlN2RM16%=vbG6mHzOQOB2M3=GU=<*noQrYvp`uh(?;!z%b8
!^1Zo-
>`q28?c|mrAxK@c`#eM`xU<Z<3V}<Ir}4V|K~U+IDfeIcpdn|!^2qt`}uy6&GPymP}khRAC`RHhU6Vfr(eAI;)^d{s3txve#J3AulStC%T1?8M
shh>dZLm;nMmYvxnXfq{(p|&#cY=IM@Gc2hDXHj_yNN&Uc9KJUh;3{0V7rZ{FC_+dBDiX3xTsm@zHN^F#b<`fA;0@OO6*WDtyk8zv7=QFE7iZ5
;o)y{Fl7Q5pe>}pU)}qUo2PXjr__1Be^ClFE^E6rON~C%WkBr1M2wpZ%0P#Q}Fv|^I0kg6-
%}8X_!dGp4#}^5tf8XP4XiU?B}Q2yR1|g?TwjJ#PAeJ+aTh9lHO-XB_&t=V|||W=~E@!C+MrvTGYN$;D9<opVzhaRqHNox;|%is`^V&dwWp+=(
GNTr0ac534U_L{^=-
t&iNj9J;m)d#vaSR&z}zwo>8TEUOwBR(2q{9Ob7v5nP$(t`D?1|5jMihr}LANzeQ+n_4R*7X_K}4xkYHkDN!Tg0G5tctCMo?6DyVH>s9;8FIBl
)DfiZI|2$m#P1dDLR+>3)2YdFf`2SDbd-
1&VSL^u9y3xAY^R|0i&lkUOK4iY?4L9&x9H96O<?q!T>KiTStiJwxHTV05P7#Zal@nb{DR_*iP&2@9+XCvY2W=3Mz9kJB3D#@?wV>PVfdRrf`(
)|%F+g-mvWW*geE9hB!-
o&I`$*T_SDlo&Me2v_@nilH<6ocC?$26{|C}IID{NwGg8x6UHBG!Zia)~6fC7{x@z$yro}{&(mD;z@sI5=Lq{ua2tMIpo2do^Gct&Fn4-
bDKF`T8)AMaJ{2e$X*i3fRp{&C|kp4@O{?~m78H*VZ;zLWFwj^X{51`uOS{F*^?!{Oo1?>~SMCV*KkKehK>?}^u6j4qNYD1P})0@PC`P%1iy7}
GOiPdtT|nu<d647S(~2oP7GR6ILIDwaj}^t(FMdru)1t1B8|+gkZa_O;VJ>bw<{>hW%z>dC8)(CJh0dRV%u&=~>pD?zCqXy>Ue>0lv3Tl`txf<
WTW9yik~{@e(c_;bqfa-HMPtwwYm<IgVe8-La%Kx-
5MYP^6do>A*jAAe2}YSfwdv*Un#5b@_!D>g0utO|hQ&$SP0XpBGatIYlbSiAA(Zn0aDX^-
9Qop;It>W(&(3cG1W*;MINHCoR<Y;7(vhxvystc~XRhn{r1HVyL+J@`%Y4?Sw%H2=_p-
!%Ww^MHo=ha~%_T0U+5;l$0G6LdjYtCa1N?<qhH^A8zt!AFVq%>Ma@v=ba9TVq?!)^H1RsrD^pyxwd6VUx|VZ~ozYYq0?4AF`;<KXlQ+RAg-
@#K}&1eU$QNIO&Q&!MC}?77)@(Qt-opKMi(1Z7S^c9ItRrs(b2UCO8-utUG#3%5;D(zsi((tVV!Lx9pOZ-
%j|)`+yeVpHvH1DCF=@pVt#hvgBGdTv4BX+A1A9?C_75pxEJ@qiyls1Zb_U{yxJ$?y2>)@DDMbW7p^?b+pW`$1_?du8a8$r(FGZ`Tr9=;U7EV5
^VS<wJ)AS5C7P34*$%%h~)m!_mr2OG>*P|(VIr!DY9HQ`kwM`6P3~TB&qb;==(Ewddk+T0J6W_^~A^M`%!NJN-
4CofKp9p)E~M9wAS2@39v`sX>aJ2+UPqiGP712eJ7kDo3%&Zv%{1Fp45%LiwEs`!2EoZ;5?ak5nIR6_xbr7t;*Iq`tEQ5tB$^>hzD5h*kWzlZ^
31fr^2X1tesxm1;bpbfLyRtM@wkC7o-
9^PnU!RQeAnf4pk)9Z6YQDWZ<{)8O3rfEfvK|wNtR4@!wSY7v{UhQ4yfvOzpPkKcu{yLn_4U30q)#dPv!fryC2%z;xQ~zDFr@^Nj#Sup6d&vN!
sIp6t^~y;@|Sx(rw{=6ChOB<b!njDJxsx9#yS*Jl*W_*ZZO<UIc6B0$*qm%10w>W3?6_UT&d>{EwFk<Di7#=ks|X&(P_bs(L_zgnZk_}6?(c8l
?^*5_z3{zW{11+w~KDn8O^Ohn&zsRtG+OvSo#rXANCKy3f~!<3u7#DYveO*PW(+Ju#Un)2W~rk}PBn8Nc9>*w$Joqy;eKC1Rdk5XI18pv;F{^2
u^#+ItuKa4*AFy%V`(D6iD?&fggG4=Bg3DpU1{^7nvyH@iL=UbHBa{l3bD}Jl_hwcWG)BMAZt-
{oy(k@ASRDn0YTz*=EH~%BS5`TH&Wd27_)t`EP%B}p5_VerAu%k!UDwr4^9-
bIZoDuwT`I2Lq+$UM7pu#WnyX43}DkW&Ef@yoRN42wG%ko84WcimG(SpCSQmKFY%_5ZbRZ|`60h;?w3OypIRn}6`6dYr=#u4>4(*($0F<x8zI%
7b!>vML%S{+4jz*3DKkGlhwa;l792P{e9R~)b{()vGr)b)St4G!xauzr0G82?Jzf3W6&(aK)~`E~Ut3ebuZf5r6#p(KE9(Yj2>955#rDLM|=yt
@Myka`;X!@$L&sXAa26I#k&Y4F&hG0o4|{B1&wk*gtZ!VZ2-Bk-*fL@WExs`35S>pwfYk}XEyTP$`(U;kMgf$cxo=P&~A+9H}q;Jup9TKxz-
sjaCIc>0Jv2DcG-cLRtLfVMACji`GWK&hGmB>8L3XWiE}?De0wX#F?4Z~bT2dF)S|)_-nw4u=tVm;J}xGf-
3e*&Z3FDW?x>aL7PSH5)XZBk(D=Gx#5Y*DAVQS-9S}vG$i>suLyE%$c<nN_i`d0+b@0pk^{TRxhRV?!>p9cP-
3a^L5u!=E+p_WDOZJTXD0PS_;+*FeqmlbktNM)pf1jJmlC`d1YnaAb-k_V6{AGtxmB_8|v<Uo-
%dQdGeHbwk+k~u?32PEm$kj)GOQ{4PlK3Gn?GJ6{2}nDL<zTw0@}lQ)ulGI@haEC{z`zjoTC5rbZe6s)JVsYHA<dW&Eqv4f2<P+V=jZ&UdG7{H
xFVQ6^Wg6<F7NW}w#bQ$hA-z2jdth#9D<$_W&oT72X9msb<5jek+*^Ei)xwcgQm-}qO>{&6sX9LK-bst2sBHM1SZziNWDvM;FbH2zhnJD|S!{R
gl>GEkeIL#l56A*BO@31G>#_8)9m)7fd!`jF=z60SGdANKr1LO_E!pD@)l|L_@D|918tOu6t|&p%AHu94866h(ki`x3z1wik>1{KG<>Vm0ZB<N
U*dbNH+E{6nr+Yjr0`)yWlY{vr6jG~ShgLHD9Tun3*KP<H^S{K8uGfc7LO?kj7j!mn<N)b3PpC)c?MTk!K<QUPB_%GWba1#{O@9cs1YlSiUA`p
}<_=|OM6Sd^W<mnqY1I#_pyC3jk<pQeHi|D?#_AFb)9&-
y*q^I=f>X(jv<&iX&0q@O+uzW&bZ|F}Jc=J1cF0R^X@KCAoc2`K!NY6|~6cE4OK{Br|JKfS@UrJvSai01TD`0yYXOzAqKp$lg11Y0M6^E^^9yW
~_iw93FPLeKiojitBFK6OS=>pweMK%uYy>|s8%J^CIfRw}j(6>aQ)O0JQ|`p->$!DantCwr#4{&SW>cV7Rwm4$MnX}s(4yek`7|M|uZ()!P-
rVnfA(E87?d})k1>sUNZ|Jx;~H(ja|m5-Wr<&h0a+wH_xONiq-GZEc;Gu6HA(;%V`AX3{4q+<C1Qa#?HQn9Lgs>^C;lsmNBpX%Y;k&5{POZ9x~
HDVHd1Bj(M{uFxoebUBMqz=ZPTh_WE{_J^e5r{w6t&UBNKUW8fBOZVDUcRx4K;q9ShZ+U8|DXegvH0`j_TtYsT-grs=Nt1a!pX$=bMuEaw2nWg
oDX0DXMf=`)_xv*fG>$u#|wzUNum|{3nH;6v^L}#wN6E;1*Rg{LIT_UD9Y)l9pC<<51)V7AM5Qe8u(h~AFfsT&qy7nHvf=l09EE6l9TcM&Of9W
OfK^e9W0>z^AB&hv31Tryiqk^g4lo1w>(BBMs32i9l8xMK4Yr;T5YOZ9{G_YM-Cs(96o&H$V-
l|zyA80Z(e@={MqxZZ??9!o^d?qIP(1PH;2FB*!t$kb8!F%C%+WG;)lF^`CNYZT#;>pIzS$MgcthqYso!!?D+9x$HYg^hb4|2$s87c>@z%9_?l
PcGydoJ@xeqQaV(qthEor6WV0E8O8N4n{Lj~t{>{=c&Q1&_4rCR3Zf@?@O^NH*XRpr+zPc<<{_Oqt-!GR-rKbluU(yd8n0xkYWko~*#Lal+I<J
!2_w(LopWS=E!hbrL5OlE<sNmoF;)|OvdHFA2&hjhe<hxsU@80?B^QBLh-
Y=I12M5o7EUJCL=0Cf2^NX8bTz|>=*ZHlo>38pZ@WJ~ZsPfOA<xF*eD*xuqmsLJ5;NHE@?{WJ0jXbZ=Tz2m1(*p+%9+X!g_%~n5(yxE<^5&7FM
+BW8@c9R_{2$8tKNYt|9w7Ll;Fs60^TTe6aEX1u`+{EKi>hQR<-
dG||Ka$e!sqqpcweC`%dggd?$)ftb&i{YFK=kw0fH}TukH^&j(^OX**Bt5%Ef!s0nhF|%Vgd!|LkX<l|^;z$HnRV?g@f8Kpc{(JYZfeen5tw;H
hA$<{<cY#JMX696rp;m#zF6KWQrULyoL0SzhkJ;m_~fsUE-&;eTXvd;a{JM~_O6N~P=97p}AF0mGkjR1c7cJX4+G8-
6K|MEr^$u(z>cA0YW0ckfm<m{sln*Df4g<$PKG_3P*O0oUZk+I0T>?`_$KaQ1~?yRgbpDgXL8dBC-
6**kYC2XH(Sck1rekzc!TLD5%b`6a=Z2NaLqu@8`R@rR$|$b}1^U--PP{L;A-;(%h2U(p?TM3v6}Y)QH}K-HfgaDpH3>Z^h-`FCn${^wao-rkS
uzIq`e|2`6I^{pq}_2;GtsKf6LxbUxo{L=o@XM!wWJFf4$pDmtRLVHyv<7T4{dEL{@0`Z6pp((d_4>LiO?smfKZmcn{yRgIm1cQ>J6uHqewL2r
e&4=HbCp~-
ESOlB@SS&helfY$4L7!lu{sjAad_3+^<x;2(Sl(3RTCX>k?tQ@Zj^2{C<meGid(hrB+4#c91X<<o$5`0*Oh=Fi`@)7y%j)#4+i@{~^808ZKQPQ
+i#_)HQ~BV!c6Zos3oX8nl8DA0?Ksn+7!pI&lMXehTa!KCUif6E%{x08?`E6m$!4Aj=Vg@X@>gAi?4^coT&lTUkEkA4zD;kfi+YGgNgKm-XUsJ
DK;4LNE&rV^xoc5qnnMxNhyBM~xk95?di@o4g>Ii@nobbhOEnR_b~qW~rlZfC3FSeAZj4RBGPu*s??u7xv3L>OMVccfkK*Iu4Rx`1G#Q|LPj>2
=cuIi}K{BIKZS}+bqoBH{3+)6r8N&}61+LU-
H>TqtKa0soG;ye*2mUB0DgN3}{dt=kSU&UyH`(3ocPu!+IkDd$jEWWEX3h+?+pjXl7B=VssX!HFtScXDrcO>wk2lb3HB#Q%F}@2v??Y4v#=CCT
VxrgGJN@tYaGm*5sq{z=yYDdm|D$}~{qdGc{9TukURPdymv_A_CG}>k&VSChrd#csF61>~=sLhpFgrZcH2!tK>&DZ^zwG&h4dY)2y!j3FKj5n6
@O;IECjaXZ<pSyqnvz!sZ_KCgPS<GU6S4;C4rokaXxULf|EqQWm&ZL?fLcWh`i}DfnbxI`Id+8WZOGCj<&dEkzr*y(u{9z2r{MDqGXHeP;kLKt
?>IgtxAMccHsB)`{LYt-
%=i&ae}+P|;9&j1^G`Em`efw*?0GfnPmrT)L_5h#g~o_IKJRs%LFb=FKSq?#e<uF>?6c2k{LdtFVZnhv*7AVQK3kwC7x<t*C03tzMpb|Hwb`H<
b1ojbKe2~n{;Br?VE*YogJ!ZDJ6FBo^GI7T$3y=oz3rtgo!sl>fB8hHcc^m>I}w8t;|khS4K_ejYA83~Wp^~r)0xJ6bd<5sdR1r&)H41<i!Jn?
K15b^Tg;Vy<nDYqJ=Hu_ssheG#h=4utQtkQjb$wQ7jDpX7;0$%1(8!4rjzQ~E1j*MD_4A+D;D$r+Yyw6CYxd?l;g~@J^^;D9q{%>$jJ!39e9tg
O=5B~sk=S~y@o{F?PxMGox8h*KK3Sk`1xNRXqA8J>z&nuD}3y<*<a%-
jyn;!e~~o0Ky#*tU%BB#7(Me(t540ui@NqbuR#o2yz9XELS1d~#A0xbmVX+cUQI^klFdu0b1mB;m1)PXT{ske*VEH<A~4fqGGg^<ze#3jk4?8M
MbX)bqyskDM)M2)f~xsn+?08gf7BwKt9st+rHq~Rm6!QnnY^n3bloBUi<Zw-``?wn&+&3kFx!`&<+cA8xL+7NpU|DZ-v(XKn*Wv9zyFTsh-
l~XzgqIEZHJanvCz@{uU73k18t~tozo#X>FjnrO?U*jQW=|@Z}q~P^tj5l_xqc4ec@(6yDGzc>dy`{tF=YZV?*_-
GydA7SCzoZpyOpx(H|fAUv<yRJO9h?cr=ZtMc<-
?v3BhrtoRVjZrJ|Ojs=JBg0+8u{8OI@ZvR2uuhgNo8<em8P`WL#qYE%bu=q0QjMT|s8fYw|EJN<Ez4r1?!-Hp>cn2)V>n-
=lX6xHghpzu|o4?m)e+w}Gv^UWS4>+Nb9px+0>45EY%uJc=@z$)_po!1D-
0^hSI<j3navkxV9XzDvK+3(V+kY^R>_6DS{8OVo<}xGND|aGiY>dUbX?EYLN51k;Bi`?Kbhr49iB<<)gicyBnHb)$c5iDOUyM<U7g6fd@g~ydg
Eom2p<^;AlV&oQW;hmEr?a;k=XFO{wS(A~f4Zaf1f|Ho%(~Y5Omx*fYR_w=iqMd0Y2g}VCMC)s*1ad_{8RHxyUV$clH_JWx?er{RL0tD^AYme0
GDkjw$FMeN{zx_FB<bSurj7|#{iT51VKv+uFpS}aHoU$r?veD^RD|3R_+L#e~Ru`h~}R<{0_`Nb-zC@^AC5N8cXZ^3-
8%8l1|)zkj!_@KOOVrM`8a#IRA9PU;ZgDp&8FVb)POh=Fzf;ytSr1^%-
+LoqPW2q{G8?$v<VT0f&soZN&OJ%qQiu*Iu~`sQ&1FhwQJAeg}9coD1$)zya2uP+Z8257RF}w_8j4TL|fa`q_W5w!T3|Tl<eipwv&7iRk*$3BU
Fadg;;2KlLkE8uL%#{IBaBNf+A*rf)pb{wl5dU*W^V4?1~s$AUj&B2wLqEGKk93FZQaqIe@b4WJ+-
sI51A$L166bVRN?n|~UKsrg>bWx>PW?tB;W+2K1s0+i_F<%j0U#?Gw*n(|I83rCt`VC`zM{T7tzY!{=Ky%U$oX9-
^ovwdz|tE$gG%@bP<kbl|?v%W-
x<g@cH&&ddOv3NVgiI7_mbwRPQ$lkG#p*8>1!GDZ$0`gc`k8Uz1y*DcL2+vV~o{Y&UXlf*+cu~S<`CahpY_<Pj9L%!GC{`*+?hw)*W4SJ501Ik
N#yzJrOcm*5{^?FfZYpj6!QORKdjLb`7R2Jt>~x~>2O9s6$68jsy8j^dqV0@P(e7DGO>NPHlViES?@sW&y}Nt-
P7p01;FhB2?K%XNJ7hXzcVW!j0t4r+6h>eF{{cWn+UE
"""
COLORS, FRAMES = unpack(VIDEO)
