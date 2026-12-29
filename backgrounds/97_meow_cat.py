"""40C3 Winkekatze (Maneki-neko): the official 40C3 lucky cat waving its paw on "meow".

The square display plays the 24x48 @ 24 fps waving cat animation stored in VIDEO
(triggered automatically when the loudspeaker plays a "meow" clip).
The round display scrolls "MEOW * 40C3" with little waving 40C3 cats in between.
"""
import base64
import math
import zlib

SHOW_TEXT = False

VIDEO_ROWS, VIDEO_COLS, VIDEO_FPS = 24, 48, 24

LETTERS = {
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "E": ["###", "#..", "##.", "#..", "###"],
    "O": ["###", "#.#", "#.#", "#.#", "###"],
    "W": ["#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "4": ["#.#", "#.#", "###", "..#", "..#"],
    "0": ["###", "#.#", "#.#", "#.#", "###"],
    "C": ["###", "#..", "#..", "#..", "###"],
    "3": ["###", "..#", "###", "..#", "###"],
    "!": ["#", "#", "#", ".", "#"],
    " ": [".", ".", ".", ".", "."],
}
LINES = [("MEOW!", (228, 242, 218)), ("40C3", (117, 198, 74))]

# Cute 9-row 40C3 Winkekatze for the round ring display (2 waving paw frames!)
CAT_COLORS = {
    "G": (117, 198, 74),
    "M": (228, 242, 218),
    "K": (5, 20, 4),
    "B": (250, 195, 62),
    "P": (235, 93, 157),
}
RING_CAT = [[
    "GGGGGGGGG",
    "GMKGGKMGG",
    "GMMMMMMMG",
    "GMKMMKMMG",
    "GMMMPMMMG",
    "GGKKKKMMG",
    "GKMKKBMMG",
    "GMMKKKMMG",
    "GGGGGGGGG",
], [
    "GGGGGGGGG",
    "GMKGGKMGG",
    "GMMMMMMGG",
    "GMKMMKMMG",
    "GMMMPMMKG",
    "GGKKKKMMG",
    "GKMKKBMMG",
    "GMMKKKMMG",
    "GGGGGGGGG",
]]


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
    for start in range(768, len(raw), size):
        last = bytes(a ^ b for a, b in zip(last, raw[start:start + size]))
        frames.append(last)
    return colors, frames


def video(into):
    frame = FRAMES[round(into * VIDEO_FPS) % len(FRAMES)]
    return [[COLORS[i] for i in frame[start:start + VIDEO_COLS]] for start in range(0, len(frame), VIDEO_COLS)]


def ring_cats(d, t, into):
    frame = [[(3, 16, 2) for _ in range(d.cols)] for _ in range(d.rows)]
    for x in range(d.cols):
        if (x // 4) % 2 == 0:
            frame[0][x] = (54, 102, 42)
            frame[d.rows - 1][x] = (54, 102, 42)
    shift = math.floor(round(t * d.fps) * d.scroll_speed / d.fps)
    wave = int(into * 4) % 2
    top, width = (d.rows - 5) // 2, len(RING_CAT[0][0])
    # Repeat 2x around the 110-col ring
    items = TITLE * 2
    gap = (d.cols - sum(len(cols) for cols, _ in items)) // len(items)

    x = shift
    for idx, (columns, color) in enumerate(items):
        for i, column in enumerate(columns):
            for y, lit in enumerate(column):
                if lit:
                    frame[top + y][(x + i) % d.cols] = color
        x += len(columns)
        cat = RING_CAT[(wave + idx) % 2]
        cx = x + (gap - width) // 2
        for y, line in enumerate(cat):
            if y < d.rows:
                for i, c in enumerate(line):
                    frame[y][(cx + i) % d.cols] = CAT_COLORS[c]
        x += gap
    return frame


def render(d, t, levels, into):
    if (d.rows, d.cols) == (VIDEO_ROWS, VIDEO_COLS):
        return video(into)
    return ring_cats(d, t, into)


VIDEO = """
c-rlqU8o&b702iMHuT;mP1;;8_9m2uVvCYinh%@aw$V1!CM8tsM{H6ef<%-`6h$l{#X<!Y#nOss6s11YC`zrMqExgZ_$G)iB7#s5?TZM7wl8|m
$DA{J&Yan6&6$1Y%$eWsmgKfwd(P}RGkezBYwz_BcLXp0_phJ+!~O9!(ZP@0{KiXnzH;W<Z~X7oUBCRviN|kw-%|&7{^G}HpWXQA^Y8e?uaAA|
rFR{D^rl0P+_3-T`kU`r+qbd0^Jka;^zJV`c6QH;$1k3HaP9It&!4(?_s$o7@XV19pS*L|)tA5b_}kul{PvwYzVpn-Z@%xukzH4P^$Vx>Z9H`J
nw5*6J-PS5+2gBMK6>uH>ux#!f$O$Ca_ZQd_CI;<`YTQzzkmJKOP{+jx##ZpTz}|=FTW)@a`;0x-u=f*x5kHV`{Y|s{OyMa<HHA@Jn+F+etvs$
$J;M$oO|^*cP!m|^!a0-dHr`AS3LN@?;m*Lwcl>saAfzkvk(8}p|AYsS4XZq|FM6Z`ufX1J-qVy$NqKtTYvukZQGyv;=fN{dhzM~JHGpke?I)p
=bpIf>K{G(_xC^jwe$Nt=nPR5sf<nQpnzNpo4MIw^6+7p+NHluoYv-l8vNIuk)N7{o4=;^LGLGRIsVwqKmF9K*U-=W4=>1_b^o`XRlmXDmpE&0
Ht>e_J;I)C|Cj9f82$9J_9?w~ljq<6_p$xbu+7roGs0l{_t(27{_s@#9pC)Z4@>NWv2D+E@Vn=2{^<>V3XVUp3=MnFu=g|l&UQF7?EOOfAk31p
A6WaNUx#1o$T}=Of8XeD&oYh;`y5*P-1Quvyv*Jo^)+ihdQ!G+yY|}MyH{5W?zfD6<VTYa*u?!das2%AUSMB7Lew|-0KohahI{s0wFy^Ze#!d}
f(D)^uut-BRL2)sWnVAW^9lM6h`hgjpDpn9mvfr`Q_#!6^cYI5gJLhE{3<G&j17Icy|lku$@1tPOa_jj&3w7y@c{s)500y=OG|Ogm1xYn2|T55
6X?7Zt+O@N8;aD<P&mz<t8hw14u|inu3I>Cu;gD$;Jf_Zl@}sV99iShrqg}R#9v{!v2oX3j04?^zbf6_^7yMXKB=|8ZsIR}U^H8sF2!G&liS$n
&4BZi1I*-K^^;qw27#xrA2>`Jd)+(2;R|Jw(frKHN-z2fLz_ACKln5FGx#%gv$Dzd?JFyc3IO;&TkZe!mixr<(h~m9))Dr8Y%XWkJ`6K6xl!a<
7C!au!;yJpTUOOSA5Up-et@R?>UCR@{dj{P>ESH)xu>CT8<p7SSFH~1HP=IP{)_c2^jANwuUpI#Mh#aaNq-T9*gXBm)#*(CzN4uPlBpwAVS}W~
Db4JkkpC*RZzlic`+N7UuPa{0006bUeS6Ut`L8V<^RpX%WDQiW`cWIHU*UWD30C|0jMhKP`a53#te8LP`6uz_-8=XZ5=%cI<3d>5Ou7%T{rF?U
SbSRg{>~xGnYn_nHv?@mXZ{C3F?v<Bk9*9~`M73nZDob^Ki%|~5~aW7>HH;g|Chr55&KKk=4Yh-!^r;;JsdgzN6;pyIxsANzm&;;vHk}Dnjs7?
T)24g!Ue7b0BpH$FIxWt?y%?Ijd(<of1hQ(T9SV^;xA$T-On^gbn#}*`FB}7lF7eU30&-LCi3sGpbMh-E0=$__P5FW`yl#a{WHLf;~VRr<&5TM
&YW4^#I{<K`5yqNpEGA9^UqLg%sVIRf4stYN*uVm>#s7@akKu%^nV1wQQrTFrT&jFpOyMQ^88&3{GX+z_4VEgX#5{&f+#Tm7T)yDOjbbs?_%bk
8;1Q~vQsMePb9B*_J5VxH&y?T`DfxU;x7kny0o5f2LGp5{fGIVPI_K$4<G2p%*y+}+?{`+3lS@)Lt>RX(~<obqxqS&wG(}8=FI=#FX1oYFV!D^
q5st^_IhGDb6tHfiG8lVS){3NCa5Q7)Hn02^~BWm+3F@=f6P`Ntf>B&wjNrfw^!UT^IP9crvF9#G2$=cuX5|4!tpyxX8)-~|BLv`;cbroSEUD)
{Fh}YME?r_pak^4THqlquwGBm`oog`*0KIjs9!VouYBQ`lwJQUDUX!f|K$s=V31Dz3-o$YKU3P@dcII)e1!fN05k>qU-&cV4?1as{-CHc?7sjg
i@&6UEcG|^@sUjbi}=gweNO(X!jnP%%Q7;c{{;Y00{UMKcsz45|C2~unCkBLX#JtAzm?Y?x|;tn{1ab)J$&gm)WP{5^uGWqf&N#Wp#O!xq?;}9
$d|ck)5(09O#cfOGWK>oY_k8Wt`UFH$i!a~{V(D#hqpQTuSyRp`7g^**pmDg>wf^C8PNY~frrHWPra{P_J7q74x;}B0PP0-FZ>zuSx(xp|4S5q
N%X&<PPFw!^Yu|ZO?^~py;e_YZ+?KL`$}_by;f~~QEPqF!EER#{<79b4FV(n64pl@#b46%U&#Gmviaxbg!s!9=zqyhY5M$(^zkD9Rc4R=7XWk%
^uHRo=5wN_ljJ5KlsAt3bv?9^^|$i+Lsxn_hJO;<T2HzUvE|c(tYNCBBiMhD>o59W#9shVE&f9PtE>J}qV$(Moxf!6zfkx;Vt=XH{EXCJ8u>pW
k0Iy(2-*Zy9g_vn9~}87GW{?79{_OhZWZZ&0RXs&ztI0`7V__^IME1r$iJ6_f-Tv9ivHK!`>1o0FEfv?zR}$ESBG#uWIVpf=6}rnU$LZtx&JE`
3={qFP&ogSu0NFax5D^Y8T7vZpmEUu!k_7eKO=WEisCzKn@Rm0tG|)@KT>~Y=>N#`cZ;+C0{;g9YDcF31pwe67C`^2VaR{UPN_UTl7tuJzsl^J
$$z2$)xem~{;%TcidO9ZDu3t|A5*yhOLF>ixSm-H`d<K*K>w>w(En;0dp$A3e~{D%^FuF8-^V5P$@m?VS%_k<Cl&_1<7YY$mHR*adSw~^C$jiI
V!c#H`@e?SnAHD?d`o?>z^qT%w~Yn$#Ip9A*HGG({;@aDN&3vrW4**o{!6s}hx%gxP&+dHF93l0LI101&>xhYQc=`H{%dMH*pmDg`d=*=q0q~y
_mzwO*Niv7%;OdMUjWcJ=zrnQp#No$?*yxz^83H6{zmHmNd1|i|0C^hEB1fM^uO?bzztDg{w=)eo0+Tt2QLrip8=p5(En;W{u1QBvhkNR|5Y{q
lIFjHKoGozMe$eN`7c>KlF5I`=9A6*SN;0S<NTLYe>o7wo9(K9i2hesN!%Vj(Ct~Py#LGH`4>LIV*Rgj`zhl?NA_Q!{{;YZ5PzZn)vkC=8c*5n
lRDxxssAI{&$TuCzvTI&Onf8^Vx+-W(G^$a?|ixaT<`xv{|f+`0{t%lXfFOj|EuBXiv3^8KxG{8u>Y$h6h!|EY8nz2cfEAc`oog`*0KJO{a-WR
05gwQ=zjq~<DmbAKg0endwj?KFE{=V`d?d5zaFV#$!EVl>NsMt)@$wCha+=)y;d)Ce5t+p0h;bB%{^No)86q)>!VH_&SIZ?8q)fxk?=`O?KRg!
bN-9<EXee~5=IRGsNZ=-|7**yxuHiR(ErNn?@0B(s_HLG^}qaVgL3_^oc>PT`d>0VnoRynlx)f6zbYhXV(SMCV;-sg&d|-W_80vxXans3vW{3T
r$f42LInLUfJ&hMRVV0wwJlzg##46tq>gw^>i;P8PsMtvj`Y9s{*N?XQ$FQE)q!CF^is9@U-&-&P&?><0YGEEJ@r=`Mv(u?1x<;|sbgvW%V<!Z
|C(q}Z~jXL`@byq=zqbKcZ8$)pNTfA<EvkE?)s}kI3F?|-(>SY=KAMY(!kvR6$^%mAYDHonEy%FKTG>tVf?HN`d<LhIOu=j&ve6|kvkei@tt6C
V1ECX)!#_{AE`ex^nc{}JM_N*07_nC%s&G_Gob&~bo|BsFB|OtG9sjf+W&?AS9f9mmvzLF4=d<@X+Zz0wf>USpJBdw+5_ljzIx_1UD|(<iNDbQ
Y8HDvv7EWCKA6NlSKlns)Hf5<6Eo_YdDePj>iTSTldnH!s}ELGe@t5sEz;X7?wI+lZzj|KqW&217x9;15=D9Z&XU=GD$)NU{&IMmqrX$>L1q7i
WhiXL{4@Gr0MHcZf3?6vLNBA<TOR$d8p1*JzZg##PdsP(J2SUYosTcKSNC_GLH`Q?nv1{Ke*sVye@UIZP&2<h8GlJmD9|McT{+D4#a}Z0FXAt!
_c{5m3Qq?4FU!c#lKmIxe*r)<p#Rl?$1^AM&xyo^sqTJ{)*s6HTY3GVtNCZcKk@a~!<T+T9h`qg|BLaedidYzd|9k)6RSQ(vj5Z^uVQ6?(f<Mf
7z~coU+rw{?b>Z)|5sfe=c18`za;u!#9t0?bMjx69#ryQmZ7jE`7hT006;UK|J4EyiTUSxU%Bl6sv#Ui|BLa2@x){QSF1t)3jmsnza;u!P$$~@
qWSu$o~Aykv|g*Hv^PIM(|yA{3e3L?8%%m#S#L^PU({M3bub$`iodM&QG>vUzl8NsNAZ{R{1<Znmu&udIU)XXg+PDDFc<3YR6d=|pVP;IT!V7`
orwnZ>hFjjFY;ey_D$74Wd0cdngRW<2Cn&>=;<WJ@zpnu{dGOGk@dIo`a@TGI);A|+geY$53%Lbf~;Yxrz6;Zk?Sw|U&LSC7_U6H<5l(kDjz`f
zvc(@zW|^qg!*5wh~K^2!?XX(di>6U{?|Oc0my$<7$?bpS%yONzW@MAK>w=+-_ZikKNqb(Ea`92`a><k`Pi|4C3-k=`@dpI19ShEt;uNpp>X~=
U4JO;Zw3Et_V^3^FUAw{Sx(w?GM}Xd{VxD$F8-qa4?tP`B{N6=t4e%?{#VnG|B{{3%;N+3uTp#TzW|_XZ(sDkwtUQI|JSqtrUm=I#NmiNKb0};
*!(m4UyN7k@yc^MURCd}jv2?RSlLGRF%tbRbG(X`{YC!^ve@g1<;->U!6f#%`eu=)zL{sQwPn;d^E_*zEp2_ay2)i@to6Ziu8+08S^gWf)i;}B
uef7W=d-o%R+;`+!Z@*jvA5g9v;RvNe{~S_zvc$?zp6c`<i9LKA^Kkc0Hv`m^;hTKLqe~o-d8UAUp0h-=zjq~yFvd8e+K<QCvDIl6vbcYe*u)m
U(!LA{a^a{NT~ls{N?gKC;wI9$sqq_85z+30strtCflt4^?yeh^Zf
"""
COLORS, FRAMES = unpack(VIDEO)
