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
    "GPMKKMPMG",
    "GGKKKKMMG",
    "GKMKKBMMG",
    "GMMKKKMMG",
    "GGGGGGGGG",
], [
    "GGGGGGGGG",
    "GMKGGKMGG",
    "GMMMMMMGG",
    "GMKMMKMMG",
    "GPMKKMPKG",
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
c-rlqf2bT+702ht&b)@^wQ15O1p5+7L$O6kE6op^zP8ae)FvfV>yOx^L<ET_l_-i>LW+e7DvG5Q(I`s&qef9`1r?>D6~X@m@gEUED2VnS5enLW
ba&s*?48+}x#!HzeY3Ok`Mi?8rsvMiot?RJ&OP^@Z@4XZ<==n)<nJDct{oiw&@HdOeAlaIzWMt9Ufc2WADwvO*7rPpaQn}Gc=oyV55MrXkNxu4
CtiNX(Z_B+^yrQIPp-Z3-rf7wcWwX4<v+ah3y+`O^V0E)=N{U9`R(UV-M4f5i{E?p$Oli}wd0!0-+AIK?>>IV_HEyK_M^Alf8xlFtG@iX)BDyR
K6>ry#ZRByd*JNxT~|JK?*8j<J^#Mzw>*04*c<jgb?$~MP9A???Y2vwxhcN)o_F1F=*2I-DL!)e12^6C`%AY)hi?D)n@{}Z`v;@L2cA0c{#So`
M||g7FRh<@?N@iM+;{YaW1sr(Z`QAP=)vDU_~d_ny?*17om<X6@~4Nt^siqWx$^u+{&woCul)G%>SrJS$LVkU@w>NQ{q*PmdHT{z&+Om!?XUg)
k*`1h<jvRo;JLrP_nEJp-{(PZ7z_p~<E(X1K(2+&JlkOQ@L`zPCBMy_*6^=3{&r;KCuZUB*Tg;;{Uj}?A3OZhPs~OQedB+4LGG-_zm2TM4K{v>
O#5sDZ(=_p9NCV4G0!K{PcOA!8Jmv(9JQN0|M7oM?Kch`hRH8M`S&-vCb2&u9<~^o`(cIs`205xJNdUivLF8GZT!q0f7)Hc-pkngM!$W7Fk|l*
+6SRY&VIw%Pk)_!t*LcbeExo>zaz^i%Gl@7+UKuldh#-RKkch&pFSyDwp@4J&Yin<72I!z{lFj0K46J`<_pLiKmWWJ*jJAb%?&;Puy};wo;_C$
;YutndH+Gs!1Dz5alVb}_yQ~Q^<q7rVC;a%`#bj80$+bQ%lw~$UItl@q0%}i_A;ukqO!@<(3jgw`@5NJP4B^Y!!fj(Z>@QJ0D$trao4Vul_=s$
wC3Fep3=7obl!^A*(&vh25M(0EOX~-oKlg);rpuV7ET;2`PUNoF28r>g$NW!)_AnZbYDC1R~W9Z-+edZK>y;eS~s^m{;G^m8tt!}_)8xc&DW++
@t1LO>+7Q#aGr92x%{hfa!b`9@D%nN4wJ@S_l|J*LYXC<pIKcUMPFfPGiUw>e+GXBf2L_xhg^O2>MElG0RGQr`#+=QK2fx?g8#F5grgsu%W2w&
p)r#?7<iV2Ph<NqH6PfPRgKTbQ`%=gV0w1ryE3k7ZkkV5RaP~qzC5GjZTyrxC;3&SUZuU4pNtsW4$AHG=bqS0v7G;sKMUj4k85idvzSrC6>&UX
1R*w0{&96W<=^+9v_V`tQWZ9c>zvZu{t5Z7O8a*5U%tP0@7kK;Wefn&*xPp$eUbm#)G^=O@FQ!Wdex_Gq<)3(=_gq2=aa5~mi2eK{#h}9GV)KN
;oZCOBP5c3fZ;+|+swKTk^T5n!$^Eu`u;8;TaCGba5MvLGiUw>KrwpNw2wwC(D}G#_wLnI*8lX=Uy7CflBe^RvirXj{*TySsy9C)^&e9INAz&y
{2xJ^pzgr11pbnd|6=_Q0JK9GUbt}a;)M%b2>{r1-(Ix-2i#%Lzh~kRN&bDF`D#i2JrjQk^Y6aVAlAj34d>rw@raRsuM@b~+sx$OBS9BL@mDVY
ZtZWI`S*?Ji}lX{bB=GUf0mQZ&zw24b%<@XCi6c4&^%|(NamlR(U^BZ*8g~g@sv1lch_HKsN-h+PuBkt1V?%QCzAR<!hBZZ|H$)q9q@lvR@T-=
E1>azpxtnXOVG=AG4szY!~QSXDOLL?lJSlGUsd*P)jwqZnfQzN%R!qyttXtr{~1;PVg9F=o|o&0N;T%x-v8w=A`IliN~!x0soa^K?7v9oXLj#C
F~(-j{15&T{u2ID^YIt@U+rSACzdnU)d!Q<=jxjcH1*8{I*^(AW}da4n7TfjZFWOBvoTYD%u*k$u>P2$o|vt^S(&}!j#=FLW-|RR>W>kB5r0{R
xf;jsEyn&+iT)Sym&4l}{jXXND)}$VP>B8)06+!ke|5k^>X2SfY5n=)^O@G459a8v_Ldjv*G&B@U-%`N>z^g%k#hULtObvf{a-@8p2W|T_P2)r
Hh=tu{ucnW1^Qq3Gw2UGX@mZts59)p0H}(;q=PK=H}vt5O#h4c%jtbi{;S55LH^4!GNAtj08jz?UoCh%3o`!`OI(=x?svNWP}bkt>knPc|783V
Uw=J(={MBF`5*MZ0BV8$SCgRsg}<bmE%3;fxoOkOe3?xD3zjnWc0Fve|EsAHf7vkNFNyva@t4Efocvd<2bKJnWhm@O{)_cL0MHKTe|5k^V*aPu
S1$X%8VCo`{{nz+gZ>x(4EZc4ZP@=MioYcKU(h7l`l9*zsGg=is<d9Kr?k(0!1V0O>Th^P2L>~vSmo$san3FEMQ5se+UlcD7Nex`m#sePWcoIZ
zl8Ns)A&nTA9X4Bf63;bx5mU@u0a1wc1q>*Gt$S4{8!}wivAY>^a}L9TDay5qNfw*CLokIj{S8#v61z+_WDCtdO8{ZB(k-hbsr+jrv;{AqNgL+
f064i`d`Ff08lUfLjS9;{!*;;mpq-nl-+-!@PEYqQoZ>ZslSx^KO&DI=l=-W1a%#gCD0#C{S%q~7yb_bIC!^;^uGWAT*P1Kf3*wwcU7F233$lA
SA>Ec*?)@u*TVa#3z9F(9$$T<x$CbE;e5z+e3Q-pWcPnXk_OrRUy)##7>|d-`JZI{p|rm>#?RWI{{;Z8gZ>x(Oh5b?xua1O-&xzt>hD<njl}<v
`ZE*%N1nf1p8Xg2KLF4;GW{<A00*%E`d=+W{!4aB)$x%eydeKoW#3Nz3;nMa#(egF6;D@mV*gk5L$COl!u?;8(_g^#%v#X@0;mQ0UrmDkSKHX@
iDmo;NqsOs^upwQTwxzi-$BMg6zk!K#~vNu=zw8v)E`UzpK-l1!~Yq~dJREf_&;L3R8f31v%ARVKO_%B;{Oc%>iS^$@MUZp3F?WN_QPu^_5H@j
9-fo*nO($siAMfQwEl<sV*t=NGW{<AfaXE}t8LI9l$}yh*hBuSJRs~w{tNxD4vbLfWi<QBMgMEg8({A73jHqtXdU#w@MqBfvd4FV)lT{SUsiu3
@qeWL%*6kZ_O}!JzhwGf_&*>+p#N2L69?_gK0w<r{|o?af&N$9@s}X~WyW99{8!!hOPc=*0zvQ=7R6sp=f7m}h>`!2%_nE`U(M?;PxD_={pCOy
Z+5HxA^Kl^C3buGK(}YD_Wmz-=U?~;i}k;%?Mudop6tIs{|f*XApS!Ct6TA!G@i2C$4$g*QvXM?pUcVquL74}nm;n)BViCD4Ze!5xGI0=%k39>
{}=jS0MHibe*r*y@fZ4EEk{@E|564j(}0KlUlpMs`d`q{kkFm=(xvMUi_fQU{UQ6m$_K1v+y90B7XY*c`d|1n?EkXIckKUi<Nu)lwfT(ekt&va
j_adNBOGhJ*0Ft<n%nEOddBgk_Sp}x$6rQ>W|$lGS1TG+U!KwND(a)oWOoN%bv@PmWJFRQbs&5Y6MHF^^I!63L8ku|Gim@p^Uf>!Uz>i-GkP=v
{V!90N2>o-SASWm|K*zvs`bBe`a4bQf64S{jQp1<*^<kD)kx4p)(@D(JW~CgAo0&E{YC!^x&ZsXtRt4o>5x8G96|pJpcd$VH3|A(U5nSG@s!;@
ZX#Zj`acT&Q?XuZJ^x3lADW4ewEmBvO;C4WSOUFNt^ODO4*)a{`d<Lhnr~12)s_+Dzj8rS>~iW@n*Yi)sLp@QG-x*eC4>E67JKx+pyVClX#QuW
jq3R77oEHQ>JZL{Ovg9b{7-iMb0ley-TxH{hKV3qKOmU@N!CA0`&(oDtPT2K0MI(<f8o#c!=I5m8b$G)U~yo6|CiO@Nc<nEKQr-v<oP@FzW@L#
USrHZ13){V|J8Q<#r`iF?ElI{NK3W<3;nPD!u~Joh$SCZ(Erka{#R%HC8<Bde0A9a=w`lp?lyhee__O5=zq0~y`EUkTvs1VVxOyTHqg{J%hnSs
tUs2iZ<dYY3hR$)>$BOS3uR<6Q-91-AFQzcn4+GTt-e{Az2c5p-1=rR{V(c|5q}YX2_{jL$L}r1{!@wm7x9<F+Z_F!S`RAwFDyf0C+45g{{n!v
K>w=)9uj&P&EE3pe>D&eqW{Hs!g%62)8Co9jp}@SxxKo-iwyc-0MK6i#r_L`s`yLl<b|5~?b-NCazcSFLFme1ZZ7_k>3<P_Ila%xf7N(0$bVTz
hK}sNK>rH>+5!Eq7CfE>nSYKYE=+y*J6(S$>u>G#hpy(IGyaLMzaGBy8|vZwGx}eQSM|gHUgygqWt&L#F_QhK+3_k;_80vx0Dz6bk@~B>jlEsF
ZS4PQ%Hv!%jQC5U|3&=e@HQv^RqH_||795pJCgrm{SN@N1NvVb@Q|2)ZuXVS{;vkYLG-^EPZ&=;_J4I6^uGY0z4%L_{{>B=tuLCdkLqdaqe|<w
dP@832Taedp#EwO(|lTgwZc8JIOmr7qBGS!ZS_$ni&4_}%T^zCGJTuIU&8vRY5XOvkGhomzhv{zTVvucR|xcXGUh`4o!Y14l@1_-(gxM~J2MTM
)!z|6UgW<j2hf)4A2R<80PTSOR}0sCLG*Ou%<<JXj{S8#v61z+_WDCtdO8{ZB(k-hbsr+jrv;{AqNgL+f064i`d`Ff{TQ!2x8qg){wg0p^uHDd
^uGY0Erj}Cu#Dfm+rzW}%X<9Yg8tVcy#dI7)fgwqe_4h?^uGWADnS3M1K&{}=AVN(`l~}YA3OE0L=Q)9|5qewklp`fYm%-%6wW^<>kp;<t>M4T
AAh0$#dtzK%SoGF=Cib*{{;Z;#b4C_0jP?<Waj99)rpVL|7siZU$Rr0dwd}ORcVj@7Xb9_?Th}`rjPmT|0)Y$I<Wss9FExYQ-)#B=AY63V!Tq1
SDxGPs(ycU%sE~~$~L->k?4PA$E!%$U-ZAg#9mJ<XRfOcCb7@eHydc`n`P^X71kfi)Hm}o^GMVBV`b;xz&wj`W+VSF*y@Aj4{xh)HuH^I>YJ6>
EAAN8`E2gHRi^(HGfpgF?CtjO?EezRUp)l<uZ02quX+zE`7g^*i2fG<Kn3W3b-+VHucz5pF8W^$goEgR0YJAw{|kQx{Xr*f&>s}VU+8}URK;J?
L6-er`uIqw|3&=e@;)d3RpZGZ|795&(EkDes0=2%tpD|Y`C{~m
"""
COLORS, FRAMES = unpack(VIDEO)
