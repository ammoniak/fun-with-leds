"""Hey, Pippi Langstrumpf: a pixel music video on the square display, and dancing Pippis on the round display.

The square display plays the 24x48 @ 24 fps video stored in VIDEO at the end of this file
(automatically triggered when the loudspeaker plays "pipi-langstrumpf").
The round display scrolls "HEY PIPPI LANGSTRUMPF" and "2X3 MACHT 4" with little dancing Pippis in each gap.
"""
import base64
import math
import zlib

SHOW_TEXT = False

VIDEO_ROWS, VIDEO_COLS, VIDEO_FPS = 24, 48, 24
BEATS_PER_SECOND = 120.0 / 60.0

LETTERS = {
    "A": ["###", "#.#", "###", "#.#", "#.#"],
    "C": ["###", "#..", "#..", "#..", "###"],
    "E": ["###", "#..", "##.", "#..", "###"],
    "F": ["###", "#..", "##.", "#..", "#.."],
    "G": ["###", "#..", "#.#", "#.#", "###"],
    "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["#", "#", "#", "#", "#"],
    "L": ["#..", "#..", "#..", "#..", "###"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#"],
    "P": ["###", "#.#", "###", "#..", "#.."],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": ["###", "#..", "###", "..#", "###"],
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"],
    "X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
    "Y": ["#.#", "#.#", "###", ".#.", ".#."],
    "2": ["###", "..#", "###", "#..", "###"],
    "3": ["###", "..#", "###", "..#", "###"],
    "4": ["#.#", "#.#", "###", "..#", "..#"],
    " ": [".", ".", ".", ".", "."],
}
LINES = [("HEY PIPPI", (255, 225, 50)), ("2X3 MACHT 4", (255, 255, 255))]
SKY = [(35, 115, 215), (55, 145, 235), (85, 175, 245), (55, 155, 225)]

# Little 9-row dancing Pippi with unmistakable orange horizontal pigtails & mismatched stockings!
DANCER_COLORS = {
    "H": (255, 92, 15),   # carrot-orange braids
    "S": (255, 206, 165), # face
    "Y": (255, 215, 25),  # yellow pinafore
    "G": (45, 190, 70),   # green sleeves/stocking
    "O": (255, 125, 25),  # orange stocking
    "K": (20, 18, 25),    # boots
}
DANCER = [[
    "..HHH..",
    "HHHHHHH",
    "..SSS..",
    ".GYYYG.",
    "S.YYY.S",
    "..YYY..",
    "..O.G..",
    "..O.G..",
    ".KK.KK.",
], [
    "H.HHH.H",
    ".HHHHH.",
    "..SSS..",
    "SGYYYGS",
    "..YYY..",
    "..YYY..",
    ".O...G.",
    ".O...G.",
    "KK...KK",
]]
MOVES = [(0, 1), (1, 1), (0, -1), (1, -1)]


def text_columns(text):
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


def video(into):
    frame = FRAMES[round(into * VIDEO_FPS) % len(FRAMES)]
    return [[COLORS[i] for i in frame[start:start + VIDEO_COLS]] for start in range(0, len(frame), VIDEO_COLS)]


def title(d, t, into):
    def sky(x, y):
        wave = math.sin(2 * math.pi * (2 * x / d.cols + t / 8)) + math.sin(2 * math.pi * (3 * x / d.cols - t / 11) + y * 0.4)
        return SKY[min(len(SKY) - 1, int((wave + 2) / 4 * len(SKY)))]

    frame = [[sky(x, y) for x in range(d.cols)] for y in range(d.rows)]
    shift = math.floor(round(t * d.fps) * d.scroll_speed / d.fps)
    beat = int(into * BEATS_PER_SECOND)
    top, width = (d.rows - 5) // 2, len(DANCER[0][0])
    gap = (d.cols - sum(len(columns) for columns, _ in TITLE)) // len(TITLE)

    def put(x, y, color):
        if 0 <= y < d.rows:
            frame[y][x % d.cols] = color

    x = shift
    for number, (columns, color) in enumerate(TITLE):
        for i, column in enumerate(columns):
            for y, lit in enumerate(column):
                if lit:
                    put(x + i + 1, top + y + 1, (20, 60, 120))
                    put(x + i, top + y, color)
        x += len(columns)
        picture, step = MOVES[(beat + number) % len(MOVES)]
        for y, line in enumerate(DANCER[picture]):
            for i, c in enumerate(line[::step]):
                if c != ".":
                    put(x + (gap - width) // 2 + i, (d.rows - len(DANCER[0])) // 2 + y, DANCER_COLORS[c])
        x += gap
    return frame


def render(d, t, levels, into):
    if (d.rows, d.cols) == (VIDEO_ROWS, VIDEO_COLS):
        return video(into)
    return title(d, t, into)


VIDEO = """
c-riJ3!EKQeg8T8e$L#R``Ec}vYSnIHzd2+T}a46t`hlE9$I`<(MCXdRB3?}0zv^FfV5~UV*N{t_F)THrPhL|e*vuzutK08)V5TLt*GHmgIK9z
mH&Co%sDgXx!DaNnP2wa+?n~EnKLtIzVmyX-_Q4oFCg0HfBW#h7yjvnhc7$fg$F9@zWje)xU|yz=*!E+`cHrQe7(Nvn%As);oHak^s-M)+;H;4
>o#uu=uiLfffqJ@@#P2o{>%#xOpIOe!xz5ZeB!uED`$Uu-AA9ST=>AY&;9(|yMD3mFAu+X=l{O)Q~&e&n}7CeH$Hd8w|@CMUwOX$@#jvx?fGJH
-6Kyv^M?<=@WKgidUE!-uYdj9Yv2FGukN1x-@7KC`|8Bpho1Vut1kP|SC9PXuWkF^ubyz<iPt=Q{Doit>N}o%<l9fa_Og3#|INStoln2~Z{F~m
fBWlq+;PF^mH+g@y_=uE`SqLs?^8E@>4U4@{||rlwZFalH@1KA)W5iS+i!jLYu6m~-rqdv%A@||)Hm<=%+V{~`@1jPTmA2^G*@16<*)90*}C^W
^uG7s`#&GwwsYILfAx;j-hJllrf;}-^_7o(;mqG2|KMj<Uh%Q(zVxZL{qAu;zT~g|aL4WI{`~4cyyDHXH@)o#XCCr_&%SKeJ)a%D{FY-szI*MT
{Pl0#^z6m&x#u0%y#9~x{Kn;Xet-U!*PZs)kKcFRt53M_$lv?Z2cJ8o`m_5!`5$+@eDtz^oVe!mo8EQU(I5Q!%Rl<`O~3nhZ~60IfB!uX|MHH;
SO58%pI-CUTmR*6zj*0c*WL4tSKW5_@i+b2Q@?f1kDmG8f4=8SKe_x(KmG6tAG+v{SAOV`@%P^|{^7s)pX>k6>F@iu=RbG&RbRU6yQh5UE!W-j
(7(LtrmueM(|3RRo`-*a$#q}(#OF8t>7{p^`?p{F@V9>OlRv)sj&FYGybphO_gk)h%jf?4p-2Dc)W7=o9iM*k(yx5~PygkI&zyVOm%jduAD{iF
H~#ZCH-BK=^Zz>b^qa1_<oZAU$$Q@RSMU9UzyJ1gU;FM)pSk|a@BXuYe|E=Ty!NmE{kK2y#4o=z_R~*(^^-fFUHvClf9ONkZ~NF|vtN4U6aU)&
?*Ci)ANQPe|36)H?|07s*ezFI{^`H@@&CK;^4ov(_8T60;fBhCcfI+ae)r?IeD3^@eElcyzvYuZ+IYeb=a2r4|GV~$H$L>%Pk-+RGwq-LOZCZb
ZvEa@$G-Qi)>q&5mv`Uwj%&XB%t!w2_x|V0_uq2gr=Pv|p+EZCuHU)mTW8$9>3`o?Kkv5P3tv6$A8sDI`TWnk@TVi!e`@@kk4;|ikuN|0hRMIY
_a7g+?B*A4uDx*gL9h7Q?|uE7|M;pqKlt^_Zr-(U;`{!3&0pU2&}%>P=)qS$vi8#Nt#GGuxy&yP4)RM7QTP*otzKQmw0iYwyaoL?2nNx*)r=ry
t3w(aBm86Q;NalUApMNRMETiIx{C0x8$<kQcAoNi{JnDJO2m%7R}x-CD;1Q_i_3%TPi!zeoC}HYk46O89~k9mxC_J$@QMaUUF^eAuBRs#len$3
qodK$(J8Q_oev8Q)`ZlF*a>xZM(c7ZS~DI}$M|?xH~L3@h2$k@T%fKl(A6cZ@w}<2DauNIjE^^C>g~bQ%dKf9`I`a}{-($;QnPtbOg)siH3#{a
ynH^-`1x&i{Hr+XL!W+r#j23M%=m?ktDurUAMqDB>O-G?enlb4kJc0;8W<=R%lNCfwkQzgfpmdxD~lYE<BN#!lo<Ks8<qrGOTNpcJs_~ORA8Sp
tzn<kO37*^jdI_zEg5BWU{Ot2>gd4V?Y785c<7^EquVH7L~NUEUyQ0%{9P;x99y>F@6OH__X<=hPVDOjt=J9*0|UbY6BE<Gir+gJef6S0^qH{W
AENB|GiBZLDKJI;>}Zhv4O;Ry$X^%!$|$3ZmXT(bVkeo%lTk()9f-6sy960!lu<?*WpqGLVQKi+t&^`;SfM8dt<*0^d(jXx0QFiLfRy&4gVpAm
^^;(d{BbnhKdfpXwHGxydQ|*qeFy#%wl~UUC;JgKI%Sm60YfVM0gm_s_6huv(!3IXG_(kNbsB#%I*`fi{;D~;zu2z!VfWY4(VA=kWt34y8D*4F
M*A<#ywp!1^M7TO(O#v3!k(PPAId3<Kg=kjCB&a4!YdW6akT&J8{vlsyTOIV|Amm8eRxn(`@cZ5rv+L)O_5*e|5~*Q0x%8$T(v3%dNP8m*YxzF
e`{7lyW5A`bU|Qm$E$R7^mKICzr8Blw+*f4zL$eWz0uK8-(eW`J08H1zlklzolSfGX84uS{zdcICCKPSAhY|6ve~=8=)U%<`^!<Es@UllgIJ$h
w+`tr%c4(tu|73n+w*1Cr$*UdHccd>j55k7ql_}bG?QI|j55k-`N-A${L-S#|DI7s%Rwr8PC;~lwLzuQte_9D;vd9Z%${R2|I5Ojld`J}4}ggY
{AWk5_MDaMZ>6wyDg9p(()qun{Mr1kjP^_XNeDDX{7F3QX8Zw;_yhI{{K+VzeT1l2>!t4g%4p9i^S@`5QAQbMlu<?*Wt34yR<t+b4~_o!eLeor
!vB@UA7+%%l2Kua(jO|xb^2E}|0|pSrKJOH{#TvM|FU<F?1%Hexbj~KymBo6HL4ORKvwr6ql_ffAzOI>xWAS$|Hg!M{*8n8sr(!BDSgd?viutv
Wt34y8D*4_N&C(&K}H#6v>3|fpJtR%Mh>)O?yqI6|247K>hDDU_pJU`Mj5@7Xc_B&P3$A}zts4np{)K_MteX)y{?e5*<TrDlu<_eJnc`_2ebL7
8D*4FMj2(apVI*ue`qoPD~mtOD5E8#B`yCY@xQy4|H|rrW%IxEl-2(-@MG4&to~O<8D+GG)Un9gUmTx&UwhsCwLJMZus$_qU;oQhpE?-qOZC6z
nS7Sz-^eJVj55k7ql_}jD5H#Cbjs#`Wt34y5?ZqQUjq9eXV0;j|7Bs%c~R?s+06fvQC9yeql^}VKM8WJ|7FG>;D|rq#l)YCGTN8O*8K$>XMc6<
Gqb<;?|RA^Wt34y`v+z7zcR`wql_}j=p{y3{Gps&?L}GqVMZA(9l08S9Or*IC*XKd3xF+)|0|pSrRV3qZ77@nW#HfM>VFlKu;W<%YeXec0QtPr
k?i%5(E&_sR+riRC6d|w)#2#=s_r}bnnGT3$iFfDQmy~BD19x<zmZW!87%>2{;!NO$|$3ZGRkOqD03`jl+l4hOH=_2*WYpQe>v3untl=L?_~AA
GRo+sM9WwIYx+f~Kd7Os{#QnOhZ0E*DJ_Zni>z{Re^s-akx@n&Wt34y8D;d6q5Y=<Vdj6&D5JeZ%UAy^i$BaLql_52&i``ce@PVp%jSQ{q}Ocz
mzI`!{?|&^`Cs_W*gPQXe=SA+=g}<wC!>sjL-Io@?Q8C@Wy`;@F3Z1>QAQapE&i;i2r5^kb_x2|nn7I89plfsIR21oTr$0D!~=+bU|<59fD#f<
DEIKs^$1!R7)JaP>h#aEv*Pj;`%~f1OhQPL=YKx<;0+<g{A&C2^y<;+*^n%*?r^O(9FtLB8_o^mKY4>y<Ktj_oY%fKrijyCR<EJ7n$uv`CP>u3
Rvv`@3HsOCwZ89DR`Mf!A&0NaX5x*R%gxWv=LnG>NI!`AD*>kPgdwIprd&+;i2Nz6rk!txM40lPw_!ac#NQU#SFdh!6!LrdJmVi<Ks1io$C36m
+FPlhMY0Zmd6?h#y#Bn8IyU8_J2D;Ljg{zg&@fNrfNM5w+QhE)@bHSE!qCu)p&|U$L|^5hXc1Ake~;`x?~^b#5KextvuLn(EY_6BuNsIdozl}K
E#mwerC1P(C(?I>xuUW7Q;mKBBL09*;a7M=GxXfwX`fTq@k8lCgC#e1Am@jYUyGu)8`}WB2N-|G$yZZ&juT&)WpdQ@{<hRRlzllWV!UD%k}eLB
SFHAdEc6*=0F=NV-~>RWK{o*E1;7okz*;lJv^DGoJSrBO*or?+znb`dsJ^h6G;SUK&fVaq%NK_jL||!)XAlZMu^<!+Htde@+ob!d62Ybj1o+uP
#Gg*EPr=WUB_NZh8dE1AQ*SxI@n>9ccP%}Qx(Yz0rW2s7C`lzIwfNI3s9+ZO=ERPk!GTEl88-?ih-J`mST@lKwH6}**;=7H982(I!cRurgXb#$
K;Q&GuGP(;BjyL;3)hlHTqP##u~=&_{-oKBT3RuJp9LK<EKr0R9d+{5Hk+*$fG~rfjP?q(S}iw3fvuKH%tlXduM_@sjE%V=3LJAX0(lrwc&oC3
y3qqNBv`FY)*nkm;S@Zc-DD2JTFCf-we*7xK$F%kQ!3t~``gOkC!@V1&n!x$v2QU32|zgY#|41K$e+Cts9YX#5@~u_5Qc*YlmH;D_(R~wj8|>W
{!<(nn4TusvY<nT1qMHqoHVdyRK8xi^-uSz`Det@{4?^BHUBgn1)vsmGXkyZ>FpVJFanK^b-0Zy)SodIBTzZ;0|z5eX+>wLBWVPJdV!|b!K%|M
8iCptV|)NigK10YXB-PZlTJn;Yyd(skfk5Y5q^Lp{JaG6&u6rE0n1Thf^J5j39u4E7bDQ9o5WPW79b}hkXB+!A<^1MVp?lq%3)k4m5pmM&`TvI
Bmphx9aGdxMy)^gMxZ8sBO&l<Aw}EH1!nK~N}`X+@x>fv_KvS=hClne2$XA5Bap2PsM8xCM<S5505phSY#k0Zpo!5j3Ilc`5E73AFTnDuoeDMw
N}Ve@N~K;d5J)TjtYs>dtwD$I_gXTen>9T_1t5b26gtR80TX~GZSjY`UaXBk%PIT-N8#s1Mjy5MHIk`cI{bn3WoLyyo=3bR5ZWQoaQ~VqgeIf5
Mxe2=vC%QqA6o>Pm;e)FW2hOR@xfLS4MLC+q=MO4q36KrQZLh~N+qNCgHD*JQfd_}1u<(6rtqWI*!U(3NCYC-0v3uk3K%v40rCGOw*O@ClhIz(
sdB&zbt;<{Q~h1TQ!Z9$ge5LI6~>>5Wwk=j&6Pwev_9Z@cv#S>Y{Hw@GM#FzRV*}umFek$f$1U+MKn0y0fnGR7b~<A{4_K8$!PDYV7Xkg>0pJP
8XE?yT&&Q89pe)YR%ir1gHBdxJV(&U3XN1SsTEp*L==EjR%jW-46kKY=)}V&Z9=7*VWff)yNJR3Oz~&b!3y1EmS_CcB8F%!1}!uE07v*KX3uga
F(nZwmY8e+XaY%0PF83~iK$S)e~Y(58|Qlw01720n+IZeIFgu*>=ag}nZ#7oJKsYMY}DQg-E58n@-CuQXdI2G6@eV#r^69`fFu08nD~>KfA*pX
MDWDc3f=Eyg`Qa1<7R~(9CNZl7na5ftyaV+06ARyVbKb$6@Td5ujyeT{uBq~KB@6&j#xByEv?W^3|cKZ4;77xCKiD7-Y*Bo7jtOYI=+(VV{&{I
Gw~<00qyrTAd4~1+klEj^-Hh;nfJ~nz84v3y<ZrC*eluE2Glf%776h`4#H2z{ww@swAXDw*a&2od}3;B4VYThi)}!5Mxe35mE!|rV;voKI@kn}
fyN*h8ymHD!xzfH4}wy&RI+k|l}am0ou%$l5wwbW@rMXB#0^Fut7!LJtUj3hmtt>A;b$B_ZoT-0KTy=cPZOUiMW8`46=QPLAgPDDu{8o^@RO-u
nGt9&8i9&~gSH}2N@Qy58We4eKn#8s(A6)hj6mZ+G(Q&{j6h8sxaeR6%HSuX%m}m>jX+537$gV*Z2-vO+RviBDvdzA{U@4wS}YKg$G`wkdA}AC
Z&0%l2pf;au@MN%J%D^c-CPVu_-SYGlTl^_+B-&|c2c4-PHs;df!b0LC``OjB-2rgMS1McxTqZ18i9!Xw6KWuhZgYDc7&hOO9p;2_3K430v%w1
K*d65v7=A~gGICDYZyy3ED*^2eBh^Vwx|sRVgk@O?|;J6QIQZN_kJxjIen9iQga{>@85#qm)Z};qmRk))ebX5+d96OW}G>`GExH;o)T{dSyNNq
Du|y81V0uCG|@jkjPx+L(%J?zHijp9j6u7%0k#2wLI46{1F|&&jf|Abpx7ET^S5UapnyUz{h&w07~VWPOPuQ1uB?)n5^0|Yhz+{P8-W%Q$q{)0
2-|*`4M=f~!rc%f5J~lfZZNsY&>#U>2tUA4_$g(&S4Jkn??!7YG(#XbZUsPKc;)Z}LZ5?N5D1AsV|F?l!Jh&)LI;)r1c|&0K^e44HaZ&yl-?r!
r+-JcnGI+)eVZ3lvCzq^^F@3bMV6K|5%@eVxhta#dsJ5FaM#ob1j!^+Y<`BYB~Qzm!B0jnt`bHb%mc;>jg+d+0<}V00T8t+Ta##omP$;Cq89@N
f<BQENDV&)W+*UNq2t{wh;De8!OtSiKO^?$pDgoyW`)*?KSZRlNs8Ex0SFjV{0RA-)uD)OAWOVTZP08wYN9qzLg6H&w?aG4KXrp2;0QmpO!~<L
Ad>)eU|FFNpcD(z>8NT6$SEnJ-U>})e-c6nn~jmuz!E|!!yl~`n%ngPMKMz(q6_>0NBF5Z!q1lM;XNP$>wt(vgf0?OTU5dHNfFygqmf!-8kabs
Vu=Z1M(F)oh$d*IZ9tkxL~hsA21Ij1L7Eg1{iP>>**d<G=wotxv3=P)zP7w*_@mGK?5uu`II3SG2f7SI^2S?M#+U-Vojx`K^;+71#s|m1$`0$w
7+3%r7#p*#jKOR`flFnKS%9Zv$SPw<nP-bcq_M4xfh8;=FUc$UNc5oMFf&0H)xr<=q>K_7NL3jl-Zl2$kF!LGEgFs3+MB`;a1?$r=_fM+?Y~AK
PW(ybBr{1gDkD%k%`6&$(s-q)xlD~fG%YJv9787W>5V|H_MZ%XGRllVd({X8H95&tMxeEeGy-w#Z4LY|BhWPZm$Xnz1R#wOD7kBs5h#P7j4~t8
-ZKK(Nla}S0I7^XZ7E{OB_<{OMAK2H6CsKUQW$|!yGDD%AJuf!WriQ%2tO}UNw6g|{{Tnx57=MLKZ_B82%hY>fk4Tcr}CU+Dw0n})kH+kwv#!@
sQ9DShKdCu{*dXYdic=<0;P97PNSg}(@`Dar{)Mhz!843il~_l=s?X&ufvsgGB3Ri2(6XafEIMsxTY};U>nf5Y=V}Z4alP8mpB2;-tonFY#m>6
^iey$Iza|M2e=Jr|IJC3F8LnkB(rjx@j1!XQmc+>LRgrSjIg&A3KIV{J>5%0py>s*{fDyw$#RlOcdau5IS4<s{Z#l-t6v~fzcM4xUN-_MO1=v@
$!to#bBXEK0yF$9NE6fRC~X9i?^<I7%HSuX41ks$fS}};1b{4RgT(;UHraqA0A#8-7y{6M5q=6%08;EaGy=ubQ2~wi%HSuXeM<==kKqAb8ABod
0GFhQ?NDh;SH@7m4^6x=Fo6}YXgaDEZGqGZtrM|Q(@`Dar<B1@M$0JC?5|d6rCei<L`+LSf<$9X3Y4sjVXQcatD{EKQB496NLitqdJ#x6|I`6~
N{;Z;@lt@F%>1)Y2|)XIWek`WfJ|0s{z<f~jKMb%Dr2ZUQ43+oukmS?m8{sb3kT(`(CYn<H*wzA1%SmL`qd)I5$zpcOsBPXd<i_6<13>B)d*w+
(@<n8nk5>sGKNLTccDD0$^Jto$QL;ykonau7=fB*2}m#kISD_&QTXY|bgzu|FC&nh02CX6OyW<{2xO3DER8^7lY|k-qU3v=lgx~^DI<_^+81vG
%HYSKemP{G&(yC2zzAeZOro(8e|RI1*`OmBfh>v3NoFkhzQE@svl4&=BT&;q1d7)=!cQ%eelprSMxez_N41k^7C#-;_Kg-!N3{`um=TCp#xROM
5dihF92*u*+R=1W8|jD7NoGsYbX2|cv#>x@Lq{TzBmC4H;isL!Peyyy24n>&d(j4D-6>GUl`$;DAHZsZ^_r^<Mifm))jQw0#2ZCx=}NExnUt?_
n&LHzM0A87;0QnMeII_7SpBlk{0t0R_DdPanwRAy1GWIfa*|m}G*M16TL21kk~s)KBqy1b_(NqN*jenh6*z{&oMd+5Pn?rXIS(uHeue93PBN>L
<#LkQPWx)HFAgzGjxS;MSByT!*<+dGE2CJXvBsZJq_G4bW(2Zs5Q;RG6d8e>2n#f}G)EHCw=L8!Ceb(-&7&fXR4z$mosV;p*-Jpw2xOCWj5h)u
;KENv`xyX%eGGtrZt8_78<ENwmiujM07wmC7=Uc;KeRT_fZORJ{IN)S7#e~286Fw@WVAN`$bpwwp&bB-SfL&EPpr`P?9>YFrq~yp8q7)@-ntAw
&JxgUQDOgCki$>2>2k7I37fP^yvmF~pydodz!82r_Idcxn}0xN{(0#Twn94)wL&}4n49=Rt<cuukISyxE&$Z#5UXgCeijlr$sA4=kLFRQ<j;{g
&>DV#Bm8tY!cR4OiZT+EFgF0|bpoK3<8BhoatlBfx>Q17nssYJ*mbc#i<Ew10mvGDXo2|Uh9BSvKN<dHw0QghQ~i$nceLkBOgNvx@`*nYpg2L8
%pEnJ_I~No9~v}lI~UjjEe;0k9bZZGF*&}Nqs-p%Rece}pCwkmfTQ}A(Ne2m%S#h`_jKAz-o(NC<thP@2g$zrPG|(mgrAHuS}uaiu+R1$FfS+k
U?Y%|{im71PevK-14sn-lK2C(@H4(=@WV6-ClP3w;RiUvPca*(8D+F=;t$X#-T>14V2%bLd+BF<yy*x(9ggq=9N}kg<4<P($>_ime{4e!7b^le
DPIdsNBHU3zu+gMjP`5sM}iMYPt-!>{aTRusrGpPhA#)l7jtOYI=+(VV{&{I7o&Z3clRUm5cMJI?lvy>_YV&bcwUh%mdn+umi>q$5c|Nu=ED(f
*nrtPJ6Ek*#g;d0I0DgTMB(zLO_+V)Fhuk7^N77#og5roIY^gRZQ8VHRT~l8K980$du|-j{3u!+-Gn!<92~_oziJTi54PI}N9>!AIAUO6XaRL{
P5+?>Z9Zso{}E$|`th3n{?+}Pk67J*#KQXig+mdce&PNtAUgEWHT|0j`w>U<_mA}-glY3?O#SN-KV#p#Wy==aM@$2UjU6^dmk$~^WPqF&`iu{3
+O%%qkV6i^=dcCBUPQG+Fx7hwfpyrzgxGr!K}6L<dRr^#@(M`UYXh}I$mT=P@*%yXZN%P-_y-1}W!(RnnU$Ch$LB$pXJ*jlo?y%V%*+H{CfirH
SI^F_nH|Q2`iC#(EFyFoTMpxvhr{JHYu0d^rxfh*au>eL-TCf(2cj-SWEqiS84n}8x>L)Jwj;vpgT7i<S3noh?bwJ2pB6s7&2*XWj<JV(4;NGH
iS2zAv{c25HN03xo7>eky2A~0hTUbnyDDaHVD=hXoJMDl@6Q|}d=+L5%Uz8w)EKp{;l7pe!5jGCHGJ@LU+U<-zp>QUhaWh++V_3(V0t}dIY7%k
Sti?ICs}Ne#elMhn}<mA8L~XU?G9gG%+}Fycn4lR5G{9*<zBp8BFhE5+}~f|HW&I6>}0vXEobjT2WrSymlnTAr-0+|{Ze-_X9AFSQFAJlqT>m1
rE*F(uXoN&S+Y9?hxaPX6<YQeh+Uido{xd0;$H!r`JIlCcRm4oQATp|I-eNDo}ntug3<$URsysPw9DaQ-HsiEi}iRj&>syiR_lmB87)?$klbOe
>k0Or`ug?jLAzW=dgvV64Agt?!PUKypqWR))!e+e_vE?I#d<xD2WoG%Iv?*nN$hB3^LpGNwD(3sVDFW)ql0Zm??2p`#=NBOY4-JbwC7&jnOWtj
hDSq-dEB45^r=a%6s#aEehBque%@|SFch&IL$F{q2;#jLj6+OZhPhVDWkBa0Ix|cGrPqZWG+fw+Rt!3^gB2^Jn;XjJW$E4;Dt4#NkYxcGsxtPv
uq^oP^UH*d_4?B6hA6H!R4bQp@&^3O&D-#oaq`PK`<^iVX<fM_{#8TyYtz%ya``9q^1uT5JeZ%K6~qK9d8xz+4}too7E+xgYhVfF0}a2-fKqXJ
V;3;HwbNpv&~o!}z(ywsTm%$niN-O|#Vs&qg`4zQDLG23<-xM!=`NuFFYx!X7hf;`HjsiEL$SWl+7xfjn=z4K9H<in8sd7QVQ2CT{}R`-GkGT5
>}dd+muDLK{C6pNrXdI<8g_KBHi8e~?E&QHBFHldfkbwtB=QVMh;G7iKwE3%nMCtasZ_+zZ~Cql3aaL?Vl5N&_Vo5tKoGElncu6E0Je&~!*sD^
Wbf#h>gX&6E&>X=uYn6Ye!IEI1Zeo%vo{)5p8%Hq-b+0Nd-gIY=L+(>s1%`dIS28_QChM?aJ7QBB>ej;Eqz3&x2)`oAOu&Xii5bpJmuDTL3#*a
H6dwGG9Rdb0c+4c@TNfkD{$+7)!wnSxB+jkEp%0@)w*xbUj$*oMS*ha{?|Y*?ebFcm$81L5h*?SQ=&$xeuczg3vwdDHX6OnW)r{uEZCXFa%yS{
%o_Al{szo%p4H)bQhw<Paske?S53&t2|SNYPXX!=)u-n5@E_7FlFh0izf_*#1(1N0-Q)Si?Md?u>JIJ@7I5Z6drV^QXt6)O674n;&iE@+3fW6c
!f2>pRl<Fs{6j7#ks?hq-Lf|4gpWN2puoaD*}_i1fJj)wfrUKN!jobH>jB+K``_8L9sgB^Cob%$fvpHpjRDI_;wTpJA`Tw16Ho}0q}X#gWpji~
!wt}|7k>;~{f_X{9~-B;yVC-m9PH{zJOOHrB`LQP_{pbL5FP<QTZ$(R;v^5$KyC?F;E8}<3Oq^f4J6FNMK$~+_fEDK8NT!>*~QKk=jd{uP7cR#
6E=^Kw^SSoDqWRkvxU^E#Dy%$E-VEUNM1q~4_Q#DRIm)xTd~!TS``2%f@Wa(#J7UZsg90%y)j&{Vy}_c6zs5m{ZatJBh*TrVsF8G-Vz|H^}1Kj
=bN?)&kCeH4kJXdV{i5#aVFPj5*V_<lUxq%9W?U5T2OJ85bbls^gBwR{b|7rU4kG8O!9F)H1stZ^H?6R3^HpV_E|8y*)}8%@y}ub#WJf!Z(|;t
r%O|ov&wO2YO|?$RyAQcuZ<NTCyj~9OZG%9;VMISF$kzgfPf;Un<X0rnk6*_Sfp_X<?F#BjV*sGsL}rC3bsb>s+*^#>gd|3ySjp~56mUfx>iQ~
4vzi?mV%bcGu7L0RHqtxYntaJb&#sTzNL{k@Y_RW^wik9fbHHbjBk1YMI+BRh(ALH@n=ZSt~1jsO{m;*C0y?7!x{`yUXVP~Y*s);akL7r@B|em
(gZLt--jVkK|3c_ouC9P<2Mk(O@gNF2n|4I2Nr2^V9<`euTE9GK__!UK5u6pCb1{L&R0W6D3WMkKJVK<F0C>JA={^`+-MAS=55%UWD&9F1@@fk
)SL3X<$x}JV=4V{i}T3!OXVL4a)-xn+wl`UVRp$eJ2tFOyLoRL%>Qm3P&Yf<ruvav2h;qX(yZARUZ>E(8N?Eew4ZZgQ{MSr0!9IcaCgWh8YO>#
B^q1tB<P7G8ap%hFugGLZ}_^SZP}F{w0sIEwp1>=@i(x3w_Fm9vohu8Ok9kIEsv;SaKMECjWA{y`<KC-LucCUIeLF<R`N`~fpG(UYPDIVUdhWd
#QzQ&h<(;hp26neY7Ozr*wgaNdTjmft<BcTGILH!o@wCz%;L_J+bLIlLcSrb@#K?Puzr|}-U+WvF)5&cptnT|ZA9`6&mM@f*$^>L!f*m;v8Wvs
0lQFLBr*Pq0vM|3tv^Fd*6L_ZfQdrEMnGvI0BUrQ{^vVeHu4O@O=3XoZ`h6hQfO~%G%O{Ke8_Jr{`;*Vumbd!Y_$afKo;!W7|EAWD~o5@<x#h`
y72?r5l>v%YjySJT5Q#f_g>eShp~qz_Jw)UXAS^)bOBoSlnM`e{_*JG<Qa*=!{G<@PceB$qaQ^^0L(ut#wqoPhVp8iTW(N($)%8VhDb1ES{8fR
N&?n_(r`W}W3S|bpsQ4r>v~PL+#U9<RS94u!bq%`Y`Hsp;sa__?kQDZU=uwLx~OBlMdcy0e$>q6iDSKGgC{|$G+ZG4Z`1>e@js0I<?|{Jg#2;I
hqeei_FMtIA#o^>C7$G}1+++G5pD1!pRc0Da;G)?kn`=y<@D?-_^B)QuCxH=Kt_8QnX#XeN_DK@xB*Fkj-0>31D3_Xx++B)2~>eCLxU#M1Vg|w
8D{DB0s|}yn|MHwkpfn=W@|)u4YO`IjkkKe(7<!G?IVGzibx=pho_7?l(R3nLrX{I%xAsK;*YDcMkX|1{itDzmSo!rKUR<CfpV@@xZD@L^XKMl
?7e+)RBBZ%TuI~^s;|kt;}ZP{i7)f>>(j!PN}WRbTD|TtU$08^HJb@|Y;k^e^XzQiK42YPS|k&gI@8S=a4RelC;%;$DhT5Eje0TE@E~kPdoQZv
!H^)pB7vHgBE%4l1TqikfJA?QI*SAXO~d#P?d<)bGsdPf8~|AfD0SP&A+}iWErOzx_SL{WB0fUBI>i=|ZkNkh`JI+R{#iPCDK(#pyjLCgv40uN
VRg##jYDilOg}Qe2hahqqq$+pkDoN`?snh@1RIGyWh07JDix<RGZk0=JGC7xR$M9qxd>7$hM|a(qV^J@qNF!d%cLy^Ksur`<k-F$02$>U!qaLo
0BTsfzN>Bmbk$MfcJ=dv;tF&DT>SPmH$Q(4i$A7^aJl6f;A)W?&a3Aq$t>sPyw-o6#`E%!!W^8IXZlpOB*m5NQ`=_*c}8uY$y??h=&`(wAnlsB
lV_}6T^xINHxh4fw4fM@SX73u7V}{!BIH65i%J&*f_-K+3d|#vjv*F`XfdG47_tdP<RTFP3q`CK^y5DaGbq@FA`X|>V!<jDkz2G0MHFP<6`(fU
1WhY>1~1lZLJ_$|3_sdPXxGd&O|U!^xHgyrFKKcut5=wpsr+vITAEcz69LAPX3J)Rdp9VGkw8ZN7*G`K>G%p738b<uCHY${5~#s0cu{{NFrtwD
>+eshvw6M9!5PJDL=@hLMghgQzmF?yMHHqs)DW6<=I!|rdt*uc_Ddws)b0IuRG+G=EGVhHQ+>(?&zb+dJvXO*$pdayD3T{@<u=u))R!hqkVG1k
+wGxBtiB|Lt!`1Csg=uZ?2DgQ7>kCx6YTABFVm;Y@=SdgbtYe(i}Wdld562sq%+tTk2O0B@h1RbBv9VOP8KVXA0AeKF@B?g0~uLtbNte$CKH*&
LA>K65{L^$EYL9}7tjO1rfcPthOgvx4kLjq$A8@{wF-;oP{ib^q2=b#3Y)zb!rP_`MNBN_NGMP~Z<J?hHOB;D_6Y?X;HT*t51_U<k>v)S%Vvx=
;4~I&Lq$(fF}|MVNW+v({fulF;r4QL?`0|pn9k*-_FnnkhjY~b-jJ(Pl6y~VO$z-8DD<Q7HJ!i{Rpc`s;-y&!b!r~;lx9Wtdc@wM4{$zlF0=A@
uppi<TC|BkN3UuIK&6tU!rx?}h%$CB#U6z7MGLaMdqe|ZSjeBc0Z)Q>hHe~MsAMk@cnl5cA-|ekNau!)V>rv0Ci`0mKg9Q5E^FD71Dehh%`38!
@$3yp_-VN0Gubz(M&QNCK86Gimj;O4%wOevit^o8rLI%lnQ~RjFJ>sgovF_0br#Wbjt=FfiCUWEIn}O(XNm^4GItBH(<k1@+TTymq}59Tfl9zQ
$&dCuXf`Jx4qc==VS(u^D)wfhUhn9b>XewVrOP-ro9G#Jxt~A9PcviM$2Nzdi0a%drD0Ji#Li$}m&8m^E6ezjtgtq%Acd-mN2<LghMquq$vjT3
=HWeO*Xe%D_lScTY}gs%V*fIjRf|7y^D=wq6OWD}wou}~u2$>ny-Vbo(EqNpT?_KeY!sOYH0I*yVCw}drqP;=^SP~WJH)r+#PM_7=5C;$fX8*F
MXf*(XED>tGc>bHC3dV=^x{uH3vmMlEHbr(S!gAleV~9vrWUW!kf*a3c(M@+a-m~ANG4p1!&e)r6s`^J_-~{$zA9%nCS$@Gw5dW7D`2?DlBdwk
1yIo3<q{CH84S_t6{V7`I)#)q8r!3f7<HOb@#4rf?hQx`lqIg$u)DCGwpGjDRK!2twig*{lz&=g1#T$$nZ8!FIKnK302ZgTba~7g)^|evRyX+K
D<l*#R|+h>3ISxHh_GTeT`MTDP(;0<Rmdw#LlLzemuke!LJ>*-OKM|symuCgXzQL?-cUrWhmuG{d;Ug|MfO-yc@X4s1&5J_q@`R=FaFe*L;ML;
@{Fo^pq6K}3a1#MVvfg)<QbqBf5JIFp*#Z&@=RHjXH4uvqC8_1Q~Razj8gpRSIRS*Y4bh6x>P{If1M09)J;d=Hdmrh#8yjZ?*(b6ZPRjuhLJ$F
1DcBjN_Hll)2vWnkwCR(IusG@Wr!(A+`$_m;3-CEQNpeWMa1a{3P7HeOvYZJ{9<+{oRzFlkjgU^S<bD7CKOSglq`oW-4b?TDi*MrE*2WZT`Fd%
{6!jpPo;wFvAJDt??uv5xvbHTM0ASe9~GXY4leK~?p7_ecgD{ow}kH3!-*_$=i;n}K%yT3a{^vjf|9CZJXow#6tQ!?*|N&dR%GTP*o3W$8XzL;
GSU^INT5K2Cmt89)5MWLL9|>+vy1u=js&XqH=5y<A=A$K_zP9#(5lWNfs#2w!g#RMg=CRHb>#~(!CqyyCd=_(t$KC*Mr%sPzr?*t{Pv(J$CGB-
fiai^!%ZLy1(J{dTy7XK?-SZr#W7$P`<KDIL-GQWY2AUp=~yMV=@veWLz$g+-%MI!>spnmnTltQ`1_?Q)@&@BB~8Md`jxzXEVR(_B$!DQHWjfA
iM<yg1C)v?mvkec<Mp>_B#>?7Sc^phS>Eaviv()AMW)r$l|urpwwKo%lR16@D0%CVy28=GF_<I9`n*J)mJ!vaWT8OrA%cz~#3I@4Ox-2(bZsFt
q6E~5jQG9J%jFr6=$xc^GU;ls_R3ZHHytobepMj%j?26*iVSM9b1Ah`>8`bT!Gg9VI7d9SAWGZ}Xbgm?A2mdofOEuGGy%JD<WMDa#0P<;!cQZC
bm|m82zW=lAwOH#xe&_jD&SQ^2p<y7_I&7%F><I|{dlZcK|+C=w)WmyO~yVHM+zkb6k=D!NrBSrO=7DKti$1H(lVSpWf_gnHL&bdChrLnfvfaY
3jC!0Ad#15t&DtS#6E}TH(7S5O3E8HbuUHUPl~v!4F`D%cLvuVoVAsg$UL!hdfK||LdGv-wY=oX_?aa<3Pt4YoEjrB9|>e76~~c4Hiq+lmXxe%
uqH=c6(WJ`gc-SjqGfkavnm~?1&POj<`<J^8Iw6ENGd7&q-4ZC1NJ;CnX~+}H^d)UtwZQwpQ)i|5NbL%oV1|K;(=a9|Ed6&%<f`-vc6)m*vD9T
{S=RMhyh}fX8!A9agcprZVvJH41;t$-ZX+MfEv(rG?e<#_CA&oMyM}_p4VI(Ojaimwz2*YeoWz+auNp)L4|WwFgZ`_rFL=hOrOl)LX17A@AJeP
HQdDsS9p&9u*UjBuTNOgt5E7ALr&wr4iTjl0#H#%wX3+RLF`vAsRR^WglI;2o=dvuVN)m~5V98t><tD$LoLOC?n_lghy|3UdHf5Zh|Lsx%6cpb
MeGJqXl>fq+(Q47NAIQ+>_AC!AIdn`Bo&INeE7Jj6^pNSLs|#&YzFe?rAWmqf#sxz8)(Ye1B53<!3S)Zn6zfi8sIb+YR+xu)S9H*Qtv7+;{E`K
`EE=$D_KTWVmxu;U&A`oR?ADVL_<RnEA3)Z{3*-sSF;J5%(2eS*E8H-nid-8)30bn2JR3n6j31&)Ok@Y04x--)v^#Fa9^8s7K&(jzZ^pmOWIIG
nfttzZ#4XdBowi(QXmTQda4Tke7>45%lMVhK$0jr@B^8BsiG;DBJtl<Bn~-~JfkZyEz5{G3;3Ej>OwP#)>XOhERE-6o&}i=WiU<AMVjXj-T29d
T>(_0u^?e-a&lf<PN*Rq42v}L3HC%eCNZa6Lq07;F3%)uQQJ<yOLiuoVy{-EceT}13Gi&c;!t3fKc9;P3e5Hy9NrNyqjjZXDWJ1RAUpeHbC^W}
^#-<kr&$zh6tE2Oc)XQgB5~v;r=AK$><0z;ZDD)!67^L3*#tXf`LRMG6wx5Rlm}DwR7n_((pW^(0>#UV@LvP4s00nN&5=A~EAUZy#*mPjA4<up
!zybsx-NLG1TW91>J?Ic;vX+C@j+o8=8ned6^e1!y=reb&F@O(8BIJ)Jj_Y`!APC~YCI7(&(0<@!W!YHTf$zo8bf{2g{sQgk!lx40>%21W{3sx
eAku?AX1NTDU6*?>qm8QK!;jy7zvcJ_a^is($_*b-<1H6X+Q@wkecF2U>^TL$j;X@G{^#}$e}{PT*$fr3Qie!3ij+}5(<=SxYb`4<)u(r3IaF&
rBl}g5j-@XWwe*b%|cnk>Xdbb=E!f4l%&2sGdnENVCYuMYLt<zh)4tq<SEf4>!{zpT5C#F7)gEcR=q*{Z>#dCl`ZXaQMbJ<Rj*pD*Xs!#wT_-$
Ie)QXq4#n$h_$am%Gsm3-&9!>*%w(*nF6v)#f(7ZfJ^PYffjSXf*ml!U^vf0Ik6qY6&<DWj9#5W`dZzr3dZbgo`r-I@pydB5M5X{Q0HisI@jyc
08`CfPvrWSuy<SfufsHBU629_FQ7D3iP(!pCek1wB_9hY4b|+Y5-1VmL5dy~AuKAGwkALvil|mBS!`jQmeS~GG_?XsY`Z4fPQ7l(KhP(z1JG5s
wD%@L5slAoFQ6GHX>6faFb#r6j}VGjFlajE99E|qjW85(5&3+U*Y@0Wlz&qE1ivlZhY>%XD$y?Eg6?)lBzaEDT)eT#%!u!OIbEM!$&aUQRPFg`
{Zpb(rJbrWqoF4Ml|;hL^K(h8x-&O7CtMk)P{i);P^76?m1#AHBBtz@EELgJ1YT??qT9Gn&Zkk|BSk1;9w=lA5{lSm3`Jz@1yv}bLc=JCp@@a3
D=Ljd5{l>~A&Zk?EybUbyR;;C$WZ_fxaDRPC0|s_Gi|wjrq?Xb0ANl;Vo+y+njHXh=wS%=iUL2f*uu)3wS9)1YGuyaoC9Jzd{62^Nt+j=P{fLj
#KAe@0~-OQD{{og><z7tfQ2IV#qvx;E0EX13GM|;4>KQ%Xfekv0+gXtI(=zE0X`H_(V0Gec?DQuVQ`7>at+ktP(+<BLZ;D|=v)cb+yimhw`Iw<
yg2QvR02y<uQ0tmh96KYs#0_D`cYsou_o{&Fvntw*E1M)0dgz&0UG!LKpU%U1wV5ANT&*h%XN#p8VD8NP3-+*eN^M#`)R>t3_$kz9HLOfA&X%9
K&bd`HU8^TJkhg9Vu1PS5+a9`5$Hh7O2)Dris>O0N5fgk5WkgvghdMy3Y6#Zq*zqdS}dhBcv_jdVRP!s8}lO<H|zDfOBJm;(We}&bF5~uK`x~<
52COQi@i6%WQ`~=mi*ZNKFjneD@_mw8?#ceR#bD<r>JH(H#fg0caTH^HG`mHSx36UMFQE~!zdD{WHx~|s2f6v1gdGxy-_4kSfAM#%TFVL@(tT@
%d#2R7ii|{qe?ZTq^Y~rm2dbBbrQ2Af4QWH1X5kpd=)(vrO0P#;g!e}<8ohwyLRS}USO_CB$H<X$BG$&biQ?g1<WbL$wKO-j@`?%akk*Z!3t@0
YJOHaUr9x4xafa{y2UpysNLN_D!S2{I+}W^u{?tl43tVVlA>ZM&y<+|y%JV8D;v})mY1UvMk&|^WX!vT!?!?`l+46VQjEj}oz3jz)C1fE!h*dw
B}z)hN`7nEo1tU9&J-H+<3a(5AEEvICU%SZsL3Q|@#bVo*J4^m7V4uW<(Z-+Ho0Vxafi;=!zo<L<#Mhs))cFnu!C6G0!}kmibhxBl2DEvrD63p
=KNny?{y~6*bvDx7Roa={KWr7<QXe|I%nT~Qk_G#S*w?ES(L_>kXR_9Eq7EO)lwu2jn*pjZ+g^lNy#jzkSo%pWY!HJXIm!Jua_TE_ou(%csr|V
`KMGVkQ`j9QX1*L;YdVYU@Dr#pG19B<up4Mw!`Y90y~A1lSr%-P7vi$QW<a^>Wk@&qJltDP|7z$cJhqGoD-DvDP2?cnUXTT7c9;`lUP<INKzQS
YywL6JfG5{;y3i{tm3JGy`Lo<sDK2!qJ~93do7n(C?Zg1P)lW0BcX^inUlq-7O2ET7Hd{lrU9HTWFuv+)MRU_#DEniDT@V^?*7Dxt<cJmJ$8Gi
F%mc!zmNz|m9bOPHxid{g)rS5X0!O<Vl!|fIou*`tz@UfR&fDTI{zynBgor_{_)h@^OC#)tCzYam5;NevISxO5~r^jXnq>&YVEd5K7Ej$3vb|G
lkAW|X;1m$o$hI=RN2!Jpk}9`h}QgJD55<Pzr8(sx!wTFO0K&np@?enCnc~H)d%R8$v1;#r|z(MW1fwTnolYh=XGq@S%2y@maraK#DUp=hvzuX
nY~#$e^am8JvGGTZ5}qsGi0t6(WkUCxdeHp&d2WP6XHk7Z)LKWM*QImoP?^IK3&1AjV~V9mrEHgB1CZ!f1s1JR4kUTQf0k&BzMvvXp=KNjxB6;
PMP-}Sw~y-M%6(;=_gIuOmqu*ra!dU4udk0>^xu$MXY)*?(QPCbV;uSP=q3aoRA-~u4NBPVp#5-E!#QdT<R~E_&j0hC%TRU<`m5f5<DUPuQ`W=
)Kq3L_^$=cyMcwdMx!RzkCN|f;{TG=b7zl1rIOUPu*8t&kID+8Q{<E1Hi%n8$cL}hj~c}P)q};Qwv~Q_0~_aoA|+b2YLhXFg*F!h*l^IkO76;9
%Z(ibCU#GVgs#EZ`XDzaBwo)|xA@*FaAIdzS1z++X6930AxTfGJ6g@MGvOTboRYmDBr!|R|1H>_x+C>1p5L{M!_t*~*msF&B(7%X+CI|xqMNn{
D*M>QZv{28I#YL5f9i`H!u?TOJ3YpeIt`YU>MC=!ETM8e=GR!>U98EL@r}s@nt935fP5ZVNw5S)c>_{!aVBCEtmE;L@x4jgGyw96?!$8Hu~wa`
7?Vs2)tiKuhtwF&WxoQIv}7kam*%YA-V0bdl*kS=E6kWSi$APhY5=MY7XhUL9p#yd^Nb=V_P}b+zQg$U)Drjd)z@=TYr&Ew94tv?VyWW@0QD3L
JMZA4tzUh8&L|s)1J+4=T|VEiF55Xv<MHgOg4SwavJ8N=MYV?g?`_bqHoUj7!4@k>wn71Ylj-xp3PJ?d?5b5KL9t5oH3#PbE*HO4zWBgVsBMCb
jPg%4v24ZfEoEO6w<(`Gw2Yq%SE|aUIPVca_gSz9T*b#epbG>jk$}7)A<s1A#%H{l_kT(10j0&C*x#fPe`4eFnjp}>Ekx6HK-^8dJOko-C_rL3
XV@6aGZ=lEHI=j!uyjhXJX7hF*rubqUZno7NS-kk2qU&5K^$r{mQz4kZgxle3_t#>GGla~G(Vf>@ko099Xqoad8S(33*{#4<2NJ;dAltxKbDt5
gLt<ET2-B{Cs4bWIKU_+@T3kT&Ma=Zl)#fZuq<zwR-Y8=R8sZRkt9I_(CB)hWw2?U6w7UID)1zyICYgOm|L<(cwfa6XZEV&-etDyzP@GCj})3@
m@LkCrK0R_)uo9C<J?ls<{p>8D02S)Zlms2C*^5vhy`xWS2gjs>d26?E&p__5o$<QniuiEm&;(%EvE;t&FK;8YxdDKIeYVFe6Dj2{L5nuue%!0
mp|J6MJDHp6OFyntwmT)7Nf4IL9L*}bNZsJvnkHD@?kxm;>@Pe2SH${mn!THs|#~U{ivatRWDQ>4#MnLVvH=gr!`V9eoasmr>Y17Nj_et^-Kdk
d`~OSQ2rsNPbtEI1zQv5XX$Bq_9iv(%Vu)T%~5?Sm7gt8#)M;aY8F^Tpyyt4`q4hY4uD|-Ubmw>)4f#sQJ;}L%xBU7vf?1h93j0<9*GVgQD<jo
M>it$f2Zf6)rbbWM!Gr>d5G};Y&&D`9O(+#Jr8kL2M4<dyDzeLGIm_^rPkTmB75sbdq@0;Yh<KcE~Ecz(a|Y;tE<`7>Y#f^n=$(!-s{MQ4I9cE
5dQ|s4glSIYo@ECHA4^HYPIrt%I=ppcpc>p<!;2^*@>&t0L+f|J=1~seZPYDj`o>vmvItvzl;g(yS4#wW5*nzeQ#l!@tc(ya%!!vDO^Qs?FNtZ
2l2OuhiOe6da4~WGc&D8yvs@_;_m92!pH3_;ZBt|3=R%YGWH?Lj{A!CKT|>Nx|&l{bpKOR!>Bt!dvLfEvJXY<h`+P5GSh{NQdBw)#xr??N@Z#-
!Xea`He(+eEDa8$<^bIX#NWBL)g(K>{H+#ABi0%oj`of(G+N3<i_IoF=b3{iCJ=kA)*8e|OR;l{EwWr#v7&%DTllsOR}$>yVLT6>Ez;(sGp$yD
yB6+lINYA+T2pqfP}qnl2*OK&2Tim+!A`~y*?Z8<v9tTsL82nj_+{*D$aNC-?oP@MWA+YV?`-_n>vik|s5Kg$h#hi!C;W`PyA`w7t0X?Z(eON9
VE04z_~~k)c9^|h@9ZoT20b)>V|JgicgO4<=&|V{?Dcp#V)qd@_o#biym^4K*Yn}C8?r;hA3n;1!rtgzj~;cxK7cPQS_~4MiSKHR4AFg{5XVh7
4vp1prkZLNAlJepijS1v^SA~9#}64l6uCW5=IHUF{y;T1*C&~2KgG-+-UErw%ef;CHZ=)WwcM4kMNQCEJWru0vh#(!f>L9<R!_#nxojYPz4k&j
!<-|ZQPcs*iDx}PULVkps7m@%@4^+y&{qMUxo!dsHGdZ%ApZ*SDlHW_RVzHQ=le=eP6ObHSQCP328HuX48ev*ZyDhg_wY`#$<I(Vp2|FTlQKd)
Z(r?NibhEjMEvNt;?Blns)0H~6_ysx%Oh=&9DyM}d1@d`F?+E;67A0m^`TbcIq*`C87V92h3McVo;)wz6Ud{9CxZ_Fg$_pWQ<1@mmu}&y;L7vl
$K&{+@)Dv$jHKX4j%?CH_z67GVW`LWp_W?-16ofewC5f%AkAJO`9o~r=SbWEw@Sc4XuWTpUC)`Ih0V}2wJ68;N^&=$Za8ROQ&LbdzWSxy(4vK>
cfX5}z&)EI;Tig}LwJ%W83K;q6A$5~j>K_P<ZuF$eUtNZoq!U6OQxerq9%+_QN}MtA3xb6Xn{UdgejJ=gi90ss*Sq1MGY}|B^Zk;)mlk+9|5*2
Mg4}gnqmGdB*%w6gkW3{LfxW@4#3O{y-|h>B|qvvY5+(@)~+s`;!7`|;L8GN7H8PqRlsvdOCW_ODQh&oRN-B(sql(hJweD8N3Z~d+3Qxg?uABd
L3Z%e><y%pVod=lpA9H~O+aopd?;0;Ax8(uk3^)I(riMcuy_EW9<R{;o1uJyeg{Sbf-%2ufk0SpYc}z$sJ!Q^FpHNZ<QI{D%sn}K;;O@Rw>-6Y
B7YEKZEZw~4=^SDnZy$rT=5{3#uJ#9$Dm<k!i4^4^VV?|exREy<2km_X=X5d*zKeMAFA*~D()<$tmWJAROF0MB{QkssQ}tZt&*EqQ5-bAALwg3
DLbqWA=HXMFpYoG7M^AWOh1W&*}<2Mc$j4O6a1dqDif(KkXK;5v=Ss4(!N|gDXY%dCqJRZyU64C<tPdaV<)AjL7>nvm7)@asw<-Cx<uhLohh`!
65j!@WKXN2i4IJlQp+*xElY(w;_)5e%0{6AOy!d@CNG%eLV3Dt?E4mPp!B_m($}M>Y@&FSc+CewrBEXr%~$s;EmS~HbAi3|(1o67);1wfK5p{v
_zG>OEN@Wu73z-O_yH|cQ7<*_JsY9G_f)pS#4R8h3^;qTm$a8cDBR~7Ht@z8R0%gN@q;;P!|5Y&l}-p^^Q}1W<0e(e*^`+$S&AlJ)TANUaaDNY
MO|n__T-RPZ^LRZdve|KF4PnMn}DT2HLr=f4F&<;o~*!MPrMEuX;4tV7$ARr3!RaDxU&)6oQmo-Pyif%bSogcI~WVoeWQlne8P4rLlllZY7poQ
J3!z^%f9(>VNw`f<68hk(z;_XV8s9g)z5pp-nUaR<d$x^v@6l>BzOpQ@Z;ITk9yfp{?<u9iGk+Zyq%$y+{5n~LQ@;5>H(FakF{CRQl7Dr^bKS;
^W94O^d00(l?W(pq!+}*+hnJOk_MiR*-Li<YQ-_n)M?M{PH_U$h_%iyYHT`*Ch2b&QAr$}hQ+rD)Z&RJA6(XOC}sDR00-p&p~S1SC)CMuAz>ad
zLpoEahTC6p-8|qUU^mz9Q2_(X4t{$l9AQnd^t3j;n-6)@@!Q>D9Be1z2ruSC%t#Vo6c8DAzm_<C>g0`9RT^daUBCt82=$WcD`B|sf22ejSj|6
v8?DLr(p?@6)1(JBwoQt@samFDPBqNM7-+B27ZDa$B4+!!j}vHDMEN2Rc~t8%TucnU5t2~q(ckecH&<Oy<gasRV3~p=`|w51pB+9Cj&c=N~S>$
IrmqoXyV5GW(p%NSX0x#w#jMM8qEFG(L;P;(uWy0g0PC+eMnvFhSUXCGt9N8JF7GAS3O=;(W`6J{S_-aM0-(!N}(WimMQpsT%X+K)lkUgaC}@d
m&+9_UJabOMhc3VUL?63DFukSODczYN&HD*VWALmH1lNlo+t8G$bw{;G@D8pOL)!zj?Qc%@})2S#FG=_)ktiO=AP9gym?6z5ajVA`8yfNBNZUH
1|vWgNSKCv?hrl;Kuo>4RkDxorNtS_?Wxs4h`Z(`ZoQ{g2O+=gYvDW*eW>Ifp`GHbMHVU#j|U|qcQp}xsGnR_l|&!blqyhwx1qC)tVQ)2OhqTe
aD_0VR>l9<nYE~a7w9Su)YR6ZhNWUyXVHfROMbr)8pmw3MxR-V>N;tje>LV}_)%IjEAddtfjIgwr&Smzx}ks6oYN$~6)h^<F!VzH*r@DD3|`Ui
&|1{wo_)_#0+z=aeta2-s9cqde?(}Jj8{y<PdV`n%Nv9yQ3Lph{ISa{2|he9$pBm>j|noE7EhER&KmTQsp7tFBztD%L2Hj%4u8|0TVM=$V%-*6
@!K2w%)nv`K=#M*-FoGlhn2-p#ADY_SwGU;JUpb-KiSTG<@3R7G90Hbf1>;(ds+pPKZBBsUlw+l^w0Sz>kJfnn+$8_`Mo$!Md*_xMnK^AwNMfY
d4b}}NdS)U`)NF>nDI*MEpUP#$xz%g__4<a7er7qx%Sq#>!GG|Ui#RE)9`HMCE<TVq%glHUwPk0^cP9_E(E^I;7UUZZ)g-+c#56J8d6z!6g}aY
=H663P=paD?OjlLOiBNtXv<NG1imjb4qKb?B<ylPgi0f!Cy~cIt$dOOIL~y$g(ji;RkRx)g8HQm-|=yilAwO6EjjeqD)meL5K7fA&EqOlzjO*7
wGD;N`bNA8=&e7@(Bau2k*I!oHqcw=4<n0RO<sY5s0=2fW5pe`B6X^zMh8z&c0%>5rF`vrao-Cp>p~0tuIq<B8;^NTtMav=<;U#u25NZo#hG1N
b`P+LV+L^WMR+hroe6Lisct$ILlV0OUGxEHddtRm<w-jullVrW5s}z?h2CUO*|nr|fX;$ZHu2TciE1$MPoAaV?xYpHh||q%BKgwqW^q*Nq?6=z
;KdVP3T=rC!wK=eXCqf8v=PrUdGu27;6eREY4W!7W5z~5^p#yI3;bdnUSbz8J&?qAzsDxJvIb=Xx`|JgQTPd^pAl<76vP?NJVYUXN>2K<r?Vyy
PZy|FJBjm)G_UFO7vlVi=6<2yMeg-ZJlu&_40d<Lk+-E%#Lh)vdmfKhMSkvAO^qjPsA7j&H1~_n)KU+3ze@aX(cCXQ<xTI+qF05@{i<VcSWR!<
jxKT(Olg5b@!T&fgHB@Zm#2rIQ1WTOG&acas@@9cezk<z^@;lw-jq7WgnmcEugt$8_;G}GAI|-10oAOBI0_l<Garg4<XFBGWO-{sUbHG3-`8Z~
7wVQ-paHTunN|{wXB24s1aSJ2&|{sh=|_elTk(qV>lL$+6#VF3TD&^w$pj92{o3Xgw@8r#K$~fh3IlB7F|ae&(l#TWyYS<AOPZ(L;&7gm?UuhL
$(BL#g7}hF+RNv=+?mCh%^b#)N}y5gTB`7*UaEfDq$55xYLg^PSWwgQk{k|*vre4U;-~g1%<M`XGS$GBSzE+_(Io$f9w11AO8Rbj%B${!MADGh
qa?pa$*bcVhn6o@Kb@2qj@u@L*7|wyrGUacWMv!p@nQ-*&wCLxHBTVTh4JmsYft*^14jhXB@B^hct9P#q8@@W=|KZnvVctwYR}QvJ(f~|CRT0W
hz!G1^Jsn1SLSKpCqlHaBcg*JrWC$(k{}7bi5hnL)sv9NJaNRyL>WG~K%Ctwzn4DMCTfvA*(W7=D#}}5!Uo<dw}_fnb?8$9$;n?;!{bmCCV$m{
#rv2`-UV$QpF(6$HavXnS{8VFvH>kHh5c!GGLq<1Z1PvZ78G>J#8UDPzVP*s-8X|xgPY7%H@_ho!sM^I;TUu*GzI;Lj$5e4t2j9r_wt8ocuOV|
lR?%<>MfYa8sYm&FjN7GuMo%-{0v2sk$DpMi6EA>5=9~iq}mbW@l66(Fd=Uw6t5IsLDPH3my3nUH=tTkbb0aUU$4F!`{KBlE=I_+5_pt&0&S0B
Bi`suHH$fOxTtHjh!(!>4K*52<PwuwYg4aC!~_Nk0ShXg!9Y-D)PUlv)m~Y)n1tw~fgjaNUXg|b!tm|sYYaS*bxJ&KS>^;10`1F>>5Fq~B5M&;
cTpP7#3bQBF{*sm5$Z3&*!5jnq%1|y&UzDpLD><Zmf7HAGVlOj$*O*;Qe)L{t$iOX<&B4Kqf3S9o;=7{nfAkz&1i(N#Tm-*A#O3EL_g((W|dJ&
mlH!}eoH3=OZd*cv^^w{9z>YGC#(x}H^AeRHK@OHFrk3U(%r<_kTC;x>qLnItMbu7TM!RZHB4tnvLV)#!`3Gas&U;R2*_+J`5d>fNv+B`z@Ql5
o_+*<zgDgGFb`NQ^x~<7h9dTW^)Lq*ZBW$#0J$s$*xiNhX;-D;k?e<>M~h~EW*#uAP!)}jVu3lp3N|=Ie_;N4-DHv$HKm3e9Fo_y(QLMw9UUE=
&1PLP#L~NM3JRO)Z3SSf#ndqB0aK_65qrJfjAl|a>Z*~<U(;qYeT_YxG|<fFbJzuz7C;iOW|-30RLVt~9e74DIg#|pHwxAY_%WitCov=jmiQk=
Hv4+KDl-e0!6f2^;!>HLW|nx*B*G&hiTVQ|ZJwdyIF->V_E}ezPYBnfnr`YTqFw!T`uVEXWmVLtpD#-cSg@#0KM&LR##@YB)6d&jfbhw2>F2dF
W^^SQp@B>d4uWr;rJsj#a0u^QxTYzKKn#Zgcbom#J`+VCrtWC!=85U&jTw@X7A9!TZqtCb-CD%&IROw<zz;N*z({0Kk`9IRCT%KmPuLeHF4<g9
;Hgy-)g>Ac6UeHcdMN)LGN;G33<2Xko70~9vS}RZHl9vbTa>NH-y`#snjbo9tcq8&_N-Kapz2Z?x~r$0)Tlfq-=JkeSCtf+xS_s*XMVv$%_s^r
HkfEokq;Rt@Ox?<Oq~x|rLQUAN<B#@(Li6XXCx(Faqtt$Kj~|qw0dzaPG5s29x*OeH03x#8iCput<?x~v!QrU^Ay+|P@OB@)*Q7LLx6PsRMwo(
o}xM(o}@t{e<`%n2CWcT656bJ{d%6gMga6~00^~!rME(B>*;usLn!cV1gIJSkeH>QtN#^t##0?pB5#c7x~MwUiqSrwt`!DT85p7A)dr#c$O4>|
O3c8agOdsbsrp|gAwjJFWqM+b^}j@JQ~fWom=3AMQS)L2tYlOF3#t?_Xi&iFi9U#_0OJ_}vie_XS&hqeW$Ut!?#>Fp)&DYabM?QpE#h)v=K5bi
UH{8e01PHw{1EEKH%z<iRn>P=Pi*{LKs{hp5)I;jC3!MEsHx}0mF7yqm5jZjsTU@z*HdA~0BLbajVB`t@ha9}pk9CEf-pQ^^{hbWRHP$rGCo*>
Fu!Gu6NGBfBd-4yUwl$mBZ+AavY%t`JcGOht@q(sw(#6y$~}jdASgQ)0MktM(iQ-dk94SkH=wBJr2(vjzu6C4C{i>hZA(6ol^#qos>*+*8>lke
GboXRth)S{Jh!MO!MzvWk}5d>U;oQ1>J;O2{V(PbQsGsi{#Qv~{|hSWe`!cs|4S_{sq249;UQiBtF!7G>VJ9h954?gr_B3lG=lLQFi&rF;RK*$
{VzRMrt5!c>`OxZFS7_F*8kE+!%OOa>Eh=-woktPmj;2NhmrB;m4E`oG7(YzFC7FK07wZzn(`N_l0YfxCou~oFeqPMqTY$GRlYni1VA^FR)Qx|
0nS(2E2Re!n;TvTsr<c)?A;JLhsZ%={VnUar&`>A_N+3_5wL{ha9rPP+V@iRrqgd}AZqQtF@cx~fjoPO2B?xhs|$cBZ8XvvKS{B{(=~yTynvoY
3bM)H4z+TFNv2ip%$S4TPi8`e`UZlpJK^{CRqzAl2x_R-A<OroVNet+gvKjYwr#@kCnCe4`4O}m>Ds3{ZH0Byy7o*dlJ(YlI&N6sNcCD&UjnGU
WYL9%I-yjuU!CLGFk+x}6W!>PG%;1bkbA?_1qJ1MQ<u-v=%&VU8S)JAI`olNOO=MINX094e`K`+pw)1W@e1nLqhK3-{V(5V_c)GNl+^!%y#A6Z
7?!U8MWCmWto{|=R7w3WKb>ozy`6l)uv#zz3QX1ivJuPD^}qBa)c-Q$m017F1VLETjO@w2zWPq|jD+>SeBrHLk>X0a{#ST^Jei^@um2ThHj_(Z
V*M|^iL|6kqW+h0{0sHJv~LwpBenpgd?kITwF;pCK%N1u67XYuvH6zx;7PO`Pgg}a#w#zek8*ryiE5@uK1&CrZFMC#V<~6LuxAD~)xUr*OO~~W
@?VlRR_L?$Qj}SijCBw-$>k`gY|`>8=$rCw_`;NG3t$y)xa@)Q%%YpA{+FS8tLJIY(R0BQ#p7yz<e^fkko3|HemqzBNi>j(CqAFnnisD|68vTH
(yMA2da<@6k2q5;`swsWc6gFBkjc0!F3+Uzi!)xt$7V!6hD82FriurPY_?|z1bx#XB}r2>C+Q20us~zqkRedu^kUF6k2q+j$^`B}5sj+Zqh|qc
P$i&n%p)rPwCrL8poG0fodH>no}TK6%7TCL1{!%ogsVy#t$m$3SV^#t_{mow-7ePuA`3;$!184EzqG@!l&t?%wJ5gE*Z<Np2d4U8BAM%diRCG3
OI82Npsw-tzs#U1*8eh_>|t2{%bWq7R13?;^}hn+%R#LFwL+8Kv_c0;vi_H91}sZc8kZDf^}pnhCBds`9+;;sAQRXB0?GnlKBsfY-*%F87i9?|
q%p@_fF}usntEZ1dS0Gdyi&l4CpDaT8u3KLtC7S+UQc|b1u63trwk{O0t898OxFLB;zHa)tpDYk-szJ1UmE#Vnt<L@HPY4p^5k%$ss9C2WKsW1
f-185Uk11W$@*V<^Ah>5JN^Dq+zDu`|HZS5^}meifm8Lrlr2UGy2<K)84xI{|K$S>0wvh_f?;O0EuD-pF`F^I(1OO6s@J0^zynqCh8C`*)i>1j
bb!3Th9|G5qo`FY?Uk4`+fe>1%x9!XI6I;}2Jp?=vV+0Jd(rBD`Ig#NTy1dA)GSM-P{-#!FGM}9K`H-xfeSk{*iWR7u_yJ*08f4Y!^wu?O5d#*
l)nB~>M<0oH@++ztS3|eOIUEA{OXF=!dJkL(iAI)AEok|EI%lb20hPomHc!bUm(LPbpmUz>}kyjDIwEWR<!VyLa9^vFL|vgb+nHbm^{OCo7}0l
7&DJK49K@cqQ%>yJPop?wp64|<Y|2A<IL0uYnY4cp<5=g=AKcDiYY({RS;?rsxEl~9s<u~zw$M&Lto}Wx2QIu10WHL6Oj#`{vgWmI^Q@Z1#!l=
xu+^TkylWJnk(ul0tA%eOrn8M|4U`aj@u;4FZ2AV3Oqnv|4aT*$?Jcq;6$c=RW;AQw*FTjvn~-eN?!j<DMm!W1D+jP3H84`EnxBbU0o@YrY>y(
i1jjrVBX}#mDc}?2SD=b3iZFV?@`ukq5c=pwFsvXF@9sc9*<|YssF`=@c0&ZA}P(Ne+MgEbJhiT4D2cK%EX?uli9pgeFybOf>)^war72jrK6{6
2~Ikw(oKBX<KgQ-QT3Ac)p;7^nfCWsPytelm~L0Tqr3#I1P!Pc88w%}*FEUzYwRVg8wn6Hk0shhD}^S*9z8GZl9O9NE$^i`DXeU9>(vQ0lMgGj
e%?LdMCA>{1j>O~Jn<6~LX7wTWpHKnU?}rq1G)bcssTcfWJm+v`Nh}&N{<_{{#S{w|0N$}s`_7C&^8*O{L>(*|3&s3Bt<ydC|&<cGndFKChLFI
Eb4!GOH}_$eWSy<Un6R_swgjsbH9xBhzREji!w$;y5j49`5JkH-f&g@FQqV+uKxwq%(D7liJ6Y+dO8t5B&e^>B+v3yCF_3yU-5K#N%I7hLZnoe
O}sjM6Y2#f_(|k@4;1jjD?%ei>#d{!j|Tan`dtCizE&wfsOs;i%@V$q$f2L-2-Poj)%!jG217w&M?vC2gN}Kd16`%Dz|ksXDPNTZVDRnuqto;i
-R0B-i;QE7t)yges`A0=+ndGUB8+GinM@BANxH&3V!l*PXZKb%O~dyMXPKJECLoY%stk}6FH;C<BMNzgKSV`>N$QK}`&xdeuDvADrgZYMtqLPE
9~!uq1*^(7vb@zKQBD0X*TfPQ(B#B#Q~%3yA}n0Iq6vKGE9l$bOsH31prV|G+|8v1EKin`Qz*Z~WmT<c9{Wn#h``xsqTv_qyCOjZ@o9yU_-&{Z
PvYudX}C(4AC%V~1VXt&W%)1P_Y=>Mm%x)W_@otOeFAG=QU6PgCsld<FZF<v)c=Bdu_0Oi%YwMcR#ue_rS-pjwHza_|K%wuUH=QJ3xSQu>VFxK
E}Z=3`IgcFtN-OCo*ntl6ZOA*Q(sc`zl`N~SaPrtqXiVEvoq^jr0ajhPlB&WoREkyt4N;NbY@XiJumLr7wWNlQp>NhS8_P<l?E6uC7#5+lHnWF
V7>3ByX*_*ASeYNPob?@l|BWAgw)Dm0`08lma2qr-g#M+fsBuo-Hfz^yrHoo5%Tv$Z{c=iv^gj6%6LW9S(%~Ew&7xfG`6r)!UCN=M1D}HKL&(4
*-xE3!Q(YBrCJ1m#1if+g#eha;4uC~Duq;S2l-uu%G%RX_zC+O=&z^@Pki6_2&NMvEAEj}M)oyEe#Zh$OMyPtO?a`vAm~^Z_%j%A4fc{fC)*^-
vR=yWu=>QMvoFl&&Th)c65U6rz!TqIWs|?yrB@E>9u@hsRZ*P?l;`;Kj8N<ImtT`1JDEV)m)5P|?x)<p384}GJzMh$<jSS`GIl?0Lj&pjXVQD%
(c~C_)&F9}z@%u!nh+0DjjR8anm*-;M@iKG68%Ss$AmUX)c+Ens+3VxUjIwt*$LG<S^Y1~<yY4KQW&w6^}lpRFZ=pm=<?FuM)kjZEvgEdQUj`<
bm8JQ@JuLD|100%?@U>GBgFb&4en-^Rq+8_{jVmJk268N=Ieho48`xrmFMe!8N@c$6XpW5ej0`PU%vTi7sDW-37I)rR~P&uOS2|s4-6CyR0S}6
op|L?e<$9VIlf;hwbQ{S8xnE-uk;IAk|wMs`IRdE6}L&(|58=|@`0rOmlAvE{tW5o6a1w9m#?h<l_F*RFYSGZ>VKKFBOF}J*Z(4qphj8r1&dLr
!Kx~N2{yHcp9BYAe*5_J^SlL(HAzZiV)}WR9-Oc+3F+sJA>i?DTec63XkoI+Q7f2?jLzGUL|36+T=MJ`UzmumW_{AhSLth3fk1;lM%_#Cta)k?
K5^?{WK>DQm8Y2RC6}LdAt>6BZq724nhCgwVmeS?*=BJzqdg&LP+Ued{GM7swX+8)FQX2+Q}TwP{Enx*<?;rerA}xp0H$x?na<IW?NW9lprNE`
MKl4)e84dESQ)gVR6U(YoKfWC5Q=6f3>S&S`Dt+pYApvaB}<tKdPR6uPT@(Kc?6gee_O(j)1zse4rek&xZ)M$+wFC%V#lrc>1(f}isCd!Wc9x)
It5QSC8)n)F7>}mC7?XpAtlL7k*ueqH%l7}fI)KsFkdOWcxr)3Km+z;a&mI*+O<<LvE<FGCkgRe@HP*vL#_E1k3P=xkB)-Ta0Bi-W=Dh?jBXyq
TSiwt3c!(!e=S-!IyxHeob-owYhr9HScx{F&!ZsP|CAr{d)}ju<Bl@^3EY6Pk4||Z|5~o&;IYRj|0F%@$%$i03$(M4e=WxiFhAp@G%+(dfzAT`
n>rbuk7-ABYHH=mmEk3S>^MX*|FMP1V<#sMnp!!v;rx)!UOD>6BhgI|`BBI4XD!E$8XSKlcQZx)>#n;FecprmvZMDBOc%rR!H(i%LIa)~(R=VU
IRCs$DE%Hj2|)onZZ)Abt0%8ReYpYr12}(2ZSs%{2fRxzL0^T}V+HKUh>k=2BZwc8R=$5!t%!ddaw&k9pwBtJzh=!`kpRP*HEVo-_3Gnd0%RBX
q)uf0IfYnuXir4`H{&mM$m5RMc**O2_OqYekNHJ>nw(_(Wyb!xBab`^-O-I?_itHy115m314!_PyDuMqJRSj)hhX-pDF8A5YB~RLM;>?7Q7aMm
{GE5+^@T5d;q!Oi`5<lpBK8FTqo^w@346$o8lW2@@6S<3;jXMieLrP#;}<af%~XRFC4(IQ<1tL2p|}#D&q2rD@VbXEeSIY*aL_@=9((M>v6uiE
9^UcZ%7~6V_H{YJ|Anx@O40xjeztEw){m0iW4aOC2*4vN!(-AGgx_Ob33o-;A4Pk~t*0$|dV0EeI)|P8uMy(6opa7PWPQ)Aw|<UaefHVMa{M>n
{IQ!E``L6q0Ni@(t!Tx~i12@-XWx6=#BmY(&71LRx^u>lTJ&6Y^UeNtv~~N<H=P~zr>E;<H<R69?z7L1`N5Mtw~;Nl$vGiE>iuK1D|pRimmPN>
S&!K9*4wH#)17rajtH+|XLR4=gf6=be|JZ8T6fQFsQc(&<6JLC$m{9?M_%-LMwgw7DCWQR{_bmgdbW3M@9N4$1a8{(-jM(GB7b-HM)dhq7tfx{
O-#K0^?U=4{elZFz@O6)*J;Fpm_IFdeh$1>Xuxx0!WS!-%QGTf0(^s*AN2=p1OtenyF1_0gSdNozyuf=7?_wiozdIg*4_O+#QbNp{~NE}cpCYY
zx?t%{!C0f`Q(#yf(809G11-qwwSIY>#xLDA?y!h<M_|zh^)sy8u|QFh%i5+)%3sa?z1V~g+6T4+3@=7ucy1eo*we}<B#{~wkMuAJ0`qhWMTrd
-}nS!zkYNSxA@iZ$4^N3&z?Y^ixBtq2;T9_0=;ukgDWRKdpwZxpM5rj+bMg<j~a}Q-KN?<>dJQ9_a~m9Z=>r+0l+WW+iqiLjQFpNXms?HQ$DwS
`zfak9P@!*LZ3W^5L!PlaP?^)z;xwhgm>b~PqK|@+Xp^yBw_#a-e?_aFaR+BS(J{v>d5VgZpL5LYZ0Aw*89&o>oT(PbK413t5vd|uphZSBElYR
*v=7d@lKH{>{g$06s8$&1KTn)^G-B^`367yA<zF9BF6qh%75#vv;o`l^X)(UuXA@%ezNk^#~urJj_9bP5L(>|-Z}o*W53gZws!nH-ap;_`ycx`
VJGVm|I<%Dee12qqb*lp_QxLkdDMS&wEv3F34n8diurMaqdxJ8Phj519{bf}k5}%$|L@;7jA-jc2yiNuzrUXl0Qc{_|Ng#+4t?VB#~y#Yck8bn
ufOS{0-=kxK7Q0it5?&T-3#i7V*d4yK5_Nqk9TZ6ZtK={1xD+B{ZA^xy&;MGeemMGz9%+4{`jSc?@2=I3SeMYZ!h0~OX5}8ycurZ?0pf@le-8#
xpH9TQ5=77trl}5c0~8xw|n;&zqsr4(-HgWr{9TQL`UHkpJEjAZ-(&ViHj$;z2-IdLAdLE@7uL&_xs-cv0ZbUHf?(4D>=O#ewlp`|HbPso+H0@
4GiqUAMCPe%rW0hgYrL%K7WjV{N5j6dg4q(yEYKo#n?Fhha*B<m@xa9U)+U9$*vodn!_)C@ylQS62t7f(T84>T^C&NouiMw5&!z)(O0d(Tw`Nn
t3!J^gXNnT{|6BN(Y3d{W!*D~-tv~Nt+)lxe>_LKjz9jUwT~ZNtD*byW<>S+=eKUX>Z*^uF!nT%@&6EgMvp%F=*^qQ&%^xZZC+To>Z+@*{o4FI
knbOjpQDfd;ui;xd@~{Ms?UEO^MCDYAN$zH=tb&!BBJfv$GSmB2ZI02OuIRLjJyr5!e8Lf_iRM;M1k<`LZ7iQ_NsZ$#y1^$=%F{>c>9e{jB)R`
Ti^4Z_iPN`gI&4N(T<MC@YJ}D^@uiJb6+l3$f0!|pd+NKuf96u$K2ss%)kB`w!TB4t9J<WTkJZ#@H8eEuMal>w1CDe-{8RqdH$~;V(iyZej;s!
TXy``gNHp>180T&c;#2#&yAq1TM7T6N2B#!=u>*|!3WQ-*D?E6bdk`S?)P7ZAKdzN<iD+3FTC)=l`D@%TLwszoe$#GA^)+5UVL$#QnSf6paxq%
{_&5K-6MJmtp(2#0w4c#v;-o4^uSZaU@M}ppe7&xc>l9sd5UpkdTJD$d1gSV3Em69B_Z8^!~L^ev$I{#de1&v2-yoeuJm>UA>o04NlZhB-hcn>
W3#h}yFg{s!n0?-Yi-0H{2M}1PB%l(#reB-t)E2{3bny#fd3FHC7v5UMwkve4DoN<hPbzZM?%(!Z78I%p`o_|^bh~~?!|L+7vs+tzR(hANT9dA
^^v!}mHfJx5%x7h%1VCVZ65lZgMXZlMThHmU3%%}%@<SoM8Y3Sf*<|p-FM%;b}d2CNxJ((uMoS_VvK~Q*HW6Eo}QdM6thoGj*QIA{A&y0OvF!F
r%ys$A^+_cBMsu!h&=B<zJXd?F|upd>q7pImtuNjsdUoMO1EFk^P>jA*vN%fg!~+P={ofJ+3i^RIrP<pZXdyfy~I}_Li~MwC2{|ye<RBCs~J5M
@}v8Pn?U&dNJNJmGP0pXB=`rmG8)-{7f0~d6<_JP1<}Yb;ay9<H!z9+mH~9<M@F9KR(1Vb*GjzQ5Ju0VPpRuGWYY}<o+^hNGK|*|zK9Nqs8kBq
QU3pCs|9td>m-h%RI`r;K_@!H)Oti{v9q(2ZSZ~coE~#b{ZaCG+=5r372AFK059OLTW;yZgw7l<p$5lv9)lin%zqMHxqbUWJ*H=#A^gvb)vML5
)#{N$#~gFaRp1wxAHR|i`@b$Mke<;082{Ka_39l+p4)olF~^{%I^ut3;eubVSKPXF`1@6_dKF^-J|evPYIWvFy!ID!gnse;F1*0=U-h4u2tWCI
_uR|{7tBTUjxFBX-gYmgbr-;2{DNF++~mBi=aIiTFgN#9$o>=<0D!R{dMFkGqPNX|{^yP0yz|aOAH@CCMnX@`y=~WP7&D^hx&_(=zVV+(L_m!`
w2{%hTkgGg3t^?ibMK-z@EZ`d*x1>LxI15d{k;(@YY?F!LQ>F!{^4KeowZ}fS@@HbH!it^*N@05@{39Bi2oI@cm-u8Kk&B8+2`En$ol8bJ@=5(
S;R1NgM|OXAHL+n^z-2lqqRTy0eLb%M0bD2%uQl{5NAZ+{J{@?@ESxtJv|==Z$hsz^qxd0Gky0>NZF72Pg%eDif?|i=QWgidLCr9IqZl>4Q9~$
<{J_JHwlpltsOl*ufXg)KWZ>D0y>|&2@&QGc`+@Z&ue-<9Gd=)JFe#^xI;642EYs=)MCq)9*%ZkevbXP<2L<-^oQ~z+OlO+EI$to_4U1`vGwr7
51$RMM_=C&XmR>*Om*_zcM{=!4Q+D75oG1znD^N}vM;vg@b4eqiT?}VEt~LHV|$U%t>h*Q4V{G7H9E<<-=~}S_fex!<oHj&KCzb2a73?ub%+5!
LQiPW+4+fZ0|yUvw2UNUwt<}E$tMHE|9EF7S+{Ll-)ZdR$^Q>O+`xq7=WS>cX20-c@H5=v6AzP>eW#sv8aIMMey|Nci@hgzo_zAjfAq7?h##|`
M(~0D$N0g+h#%3L5j!}A#QhQeodEn1+cSx}yB57e5j*<68$asjeQV)l^g4YnljeT-FkaY6Ua_0Iy0F^%7k7tr9{xM&k{t^X`;Hwu$A1S5+(5_e
_a?7By;>z|7U75F59|QEfa!e)ypb?}?|W<3d}RD19~mDXFNAHrLOv%UwiDik={I-m=sJ9cF=HB!3AK1v{lU8*eDF@x=&~~?{rEKtulZijnwYo-
?|K({?V}s`;GK8ged?p@KXb+zkFNjK-+gb5NHPDe@o{q5#>eZ0Q;%73#2M)G{8<SaALqv#;m1F|!20vOv(7?~5M?Dl1aawV!hbdTb!|7fdAWOK
{F}njPxpWD!D!31WcT;p{hjY1VV3I;;*1F~|NY<3%=|i{&z$_NZ+*-E%x6|%`p#!R`&rg1;te)!dJZ!q+Ih{+X0vw6DW{y?Y;GOG{78Gi$3YbF
f8e?2cJ7?pxpVx3JFoc`;=dGi3iE>@!rv%;=R3G>haL8^m%R*|QFdZFZRgI%KDcw|si&TL3Bi}~op+b;{!xSbzeDKMQ;Cs=nrx4qL!S>G`yU~D
PtWyt;|8QZA^*3B+96$hal1Wp@%X^Nzzr8sx(lt{GBB`e0Mj<|-QGcXXTnBX$l6EnyJzTbZVjRa{_13OH~BtoV1dwe7&`9g+(A~JOjfO?TRH_|
><biYl4~(N&uH7W2m(HICZ*H{OlS?d5O~8SmmEZ>uManP_n9XV_MUf6P0{rSk^c!hY0&e|cj7gD0P+7Y+&yNG8u0ul^-NEXU((liA%f)B$K4_9
Q^Zt?{`=97ess@0g#V;_dhn~{63qTq_#-r!-*FG3Uwdmz;C94*9#Vo3JJyA!A!>l$5GS5^;s!>~o`@GtB=jG*-;SS&Sk;<-?%C;Qw_UfP@6FpH
dh=EQb|V4)1w`9Fg8Ab!0pt&EgWEQQ>>IXWcL(Ms_P3*+JL;%%xg52)k$e#M2I{gxzlu*k&6qKvLGoQjyLa#2fsPHpiru^4!QO^5$A0t;FKj=P
v+%`&&3AX~06+gZzJn`P?4BVnPyqgLdy?V?;JN2!8|dG6zYBI(jykG>KhKpD^xShBIhvh?v$Oa|h0(@x8Qm?)N`CO%8^Iee0nAUmZk62-UX<dm
qtBD10pZ`cv9WU}-Tm&}WLQ&s6={UHV<PMiJb;D2>#+5t`**J^h7DM&H@rdMf8YV6p1<b}=ptclkQ!t{enRhj=i4de-~RU3z3#U!zx;A=`5Q3*
I}m}e0faq_|BN%3Vf}T8E}y#m@+oln<^OQT8Pv~u`Q>Mv@dm{876{)I@)N_)AN;`|9ERvw^Z|z*7P3!Gp`W<Hg;9UbIOCD4??7|}CIF5&;%NZ-
ckk|G4=Y*Szq_~_QxEyRV;A9m`iPMF$+oKz{rMSe4Ozt+T*)rZ8RUDazK$Lkcki$(^JL}I>+ni;ZR;X2_UkBrv=*)Y0^LHjuq&^OpPQ>{gl1;w
mV-n>t8TmPHrygaq}(4-{%Pv=LONvZ6aC~T-~RU7FunclSF$ZRfcQb}9d9Q0@f@OuvId|0WXunC-?tTD?+p6fh3_umzlCbL^O&x^7Oy|!48jl2
*nQu9TelK+@a#Lt21GG#{`kkg`F*w;vEyy`0o3BPxm<VmuTEt2`*^ILh(5pi)vqr6{`c`4?}3Q!`~3&*d*G0NJ23}h9T)HU%i#3W$zUe@vBCq$
U(X3WC!BZ!qZ3a6ukCrm>7j`i>4LAiha*5fN1SlN5mW?0zmD6ynX@<}eomtTl}dM|f{xJ{$}F9ylhXDv9e#NDp2MXU=u?Ys!T6^>g}6WUsW+wy
Q&8C(H~4<L4c?Fb<#LrAddCjo&*4e^>+r)L<cO@oKSBxTK`eE4h2m!y-pCz`DnaL<Uw2X46aH`grI*sz#if^CO6}Fpi7B1Y{|{VFFTnXckw$mi
!Kp8-k2iL7bUglYL>(P~+PbjqDKv^D_&0C<*<lwU1i-Hn^xvlw{N3HJ<!ILxS1i17;UdhB7cu{*DgSMZzg}mo52Mc&*LHVb{YKR9hw5||M|U?8
FpeSn-xTtPc9GA0?sHoTTeb|pam$v6)`u&JXmSiT(!G-MuU`+&!SrAM^<Oy7yjXk`ef9U>`2Uv=0gx>I$&(WV-h;{fcChN_h#t@<kX#;6b=_=a
Ax_R+AR_G#5CFrR3mgODjEojwxmCanbTX|NEchHK2oVJWh-w6YN~{8BM}(Ax#VUvd0P^b4!T
"""
COLORS, FRAMES = unpack(VIDEO)
