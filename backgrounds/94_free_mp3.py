"""Free.mp3: 20 seconds of a pixel music video, and dancing notes on the round display.

The square display plays the pictures stored in VIDEO at the end of this file, over and over. The round one shows
the title running around it, with the escaped music note and the boss in between.
"""
import base64
import math
import zlib

SHOW_TEXT = False

VIDEO_ROWS, VIDEO_COLS, VIDEO_FPS = 24, 48, 24
VIDEO_SECONDS = 20.0             # then it starts again
BEATS_PER_SECOND = 120.0 / 60   # steps of the dancers, in time with the song

LETTERS = {
    ".": [".", ".", ".", ".", "#"],
    "3": ["###", "..#", ".##", "..#", "###"],
    "E": ["###", "#..", "##.", "#..", "###"],
    "F": ["###", "#..", "##.", "#..", "#.."],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "P": ["###", "#.#", "###", "#..", "#.."],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
}
LINES = [("FREE.MP3", (20, 18, 14)), ("FREE.MP3", (225, 40, 30))]
SKY = [(255, 205, 10), (250, 190, 0), (255, 215, 50), (240, 175, 0)]

NOTE_COLORS = {"K": (20, 18, 14), "W": (255, 255, 255), "R": (230, 40, 30)}
NOTE = [["....KK...",
         "....K.KK.",
         "....K..K.",
         "....K....",
         "....K....",
         ".KKKK....",
         "KKWRR....",
         "KKKKK....",
         ".K.K....."],
        [".........",
         "....KK...",
         "....K.KK.",
         "....K..K.",
         "....K....",
         ".KKKK....",
         "KKWRR....",
         "KKKKK....",
         "..K.K...."]]
BOSS_COLORS = {"K": (20, 18, 14), "O": (255, 120, 30), "W": (255, 255, 255), "R": (230, 40, 30)}
BOSS = [["..KKKK..",
         "..KKKK..",
         ".KKKKKK.",
         "..OKOK..",
         "..OOOO..",
         ".KKWKK..",
         "K.KRK.K.",
         "..KKK...",
         "..K.K..."],
        ["..KKKK..",
         "..KKKK..",
         ".KKKKKK.",
         "O.OKOK.O",
         "K.OOOO.K",
         ".KKWWKK.",
         "..KRK...",
         "..KKK...",
         ".K...K.."]]
DANCERS = [[(NOTE_COLORS, NOTE)],
           [(BOSS_COLORS, BOSS)]]  # after each line: (colors, pictures)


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


def video(into):
    frame = FRAMES[max(0, min(len(FRAMES) - 1, int(into % VIDEO_SECONDS * VIDEO_FPS + 0.5)))]
    return [[COLORS[i] for i in frame[start:start + VIDEO_COLS]] for start in range(0, len(frame), VIDEO_COLS)]


def title(d, t, into):
    """The title around the display, dancers after each line."""
    def sky(x, y):
        wave = math.sin(2 * math.pi * (2 * x / d.cols + t / 9)) + math.sin(2 * math.pi * (3 * x / d.cols - t / 13) + y * 0.4)
        return SKY[min(len(SKY) - 1, int((wave + 2) / 4 * len(SKY)))]

    frame = [[sky(x, y) for x in range(d.cols)] for y in range(d.rows)]
    # Position from the frame number like the scrolling text, so it moves in even steps.
    shift = math.floor(round(t * d.fps) * d.scroll_speed / d.fps)
    beat = int(into * BEATS_PER_SECOND)
    top = (d.rows - 5) // 2
    gap = (d.cols - sum(len(columns) for columns, _ in TITLE)) // len(TITLE)

    def put(x, y, color):
        if 0 <= y < d.rows:
            frame[y][x % d.cols] = color

    x = shift
    for number, (columns, color) in enumerate(TITLE):
        for i, column in enumerate(columns):
            for y, lit in enumerate(column):
                if lit:
                    put(x + i + 1, top + y + 1, SKY[0])  # shadow
                    put(x + i, top + y, color)
        x += len(columns)
        for place, (color_of, pictures) in enumerate(DANCERS[number]):
            picture = pictures[(beat + place) % len(pictures)]
            left = x + gap * (2 * place + 1) // (2 * len(DANCERS[number])) - len(picture[0]) // 2
            for y, line in enumerate(picture):
                for i, c in enumerate(line):
                    if c != ".":
                        put(left + i, (d.rows - len(picture)) // 2 + y, color_of[c])
        x += gap
    return frame


def render(d, t, levels, into):
    if (d.rows, d.cols) == (VIDEO_ROWS, VIDEO_COLS):
        return video(into)
    return title(d, t, into)


# 256 colors, then one color number per pixel and frame; compressed.
VIDEO = r"""
c-rlqyOQg?mfz93G%2-
uH>E~5)%|U4r6+Jaf$PMMCv^EC98dWP9Gt3g<|>z6W#<kYoW$i9m|*PS1QR)SO*pxOZ*bwAxGjp1Na_FU)_nm4L11yMMS%GI|NrCf|M<7R|DXT
(``>T>^1uJrU;g~3zyG`c`PYB>r$7GPzxjXv^^d>*>DTZ7_Rs(0zyIg|_Fw+PKl~^5xBvcc{_r>d_t&5P)j$355C868vp@ggPyh0-
{>9Hf{53!PU;xaJe0nSu=1=3u*MjX&OSimwgveJJEBWST2>A~vzj}92kHbMf+VXY5>-?3VOi`q5ltAa-mDhhVZ=HXmSf;~Jl&312TmI0HKeY0n
CrctS3GFc{@tj)z393Y{Fn=0v3${-
q<!}8ohWwa&KSqA`qX(#!sp~WNK@{ha#Rrrh000000001P6?};8?@Y^IyNg4Hcv0;79lML!jvfF20001h19s!<Q*gil00000003~nra7Jv4j2G
nF4}ggw2S92ZK+X1<+ZwQZ;x6&V*VHB*pct1uD(^{+Iw4U=U;x(CoNW_>ukUzum9TB?Wlj&$jC3x8uF8Fo?yIQK3&b&(UV@wm0z~K(Jkrrupxg
6Mv*7)Znr$659^6L4C^860nGmb00000004k1MIA8zYpzEQ@gl^F000000Kk1aV3_{}000000002fbigqG3jhF0Z9CB^A(V+<G<n-
Zs8QuPW#ZR>8nWkapZ{epzhnNFS-
v~}tFw95lkd#`a>`@=7v_IWLM56%jkg8cr;+lvei}o5%)KASVXz%NK&?#7{{jF200000fGY(bF#l_IhYaze*!4Sh7qcBb00000000LJ^S=N900
0000APj=80LQg06?j2vHlm<|HArT0Q0{Lnz5rNy_PHP=Ny~>_j8_PtH=B=000000002EQq%$Szvg=65HCW!2mk;8007*#1BUru000000000mO$
Q9~zW@M0^PyROjKWCSL@mtnN%5hdKboJOj0q|U`8G(tdeO;Ri(c(G*J3;Myx;HFPwI8Omh$3d&zH+(o-Ye_ydl1n@{;BY%cXp-
lk85rop_v1r;pWY^|9G(PC{xgUQSY6ylh(e3rY3AJBjSI{Ash%FY;Yqez%qnk^fTUFHhJ~Uhbb1F6V8P=W<?_XSY-Nv+AT*osi|n-
BF<=)7|b%KCAM-2&8oLRpz>r5B*f4D(J<4Oa5ITWty+NDaOm=^-;-
p>CS2DHl9S#emx$ap5)`HdQ&2k_#VsF=b$78@g+?>tS}!R!~*Gd^7%Q6G8-
uy7PByuD&sv?FqlQXPpQj8{Y2&IDX&j(Ur&Y3|5DH59KY(l<_+GCh4@!h_-
>jOZ|wLbDe{+Ah3VCWPxh!EsxTX6`*dEL<*(%{x@n3{X~b@o|6RMM`N~w$)Kg2|C`;JaYM;ye#pf@LtA3j0Z}BYXzIN@OFK-
&Taa92E^!fI6UtRu_jiXT6gw&6<FrUP1CR8(%s$g)trhQ*6@_~$>SzEf$KHv_!2h`6@9Bp(P@OgLL1L|ic>IeD<++m9xB_1-
5(9bQhLFfle%lw&hi=4wHZ5TfQ++~Y|`hofZGq!!`*?dC%JiPjW?*(qu%O=$2Ee;<-
KmJ^vnp`seuwWwN4;2`H*eibv;`qZ)bDFoW&uaW(vn4!Emxu8aCzq9hG3(@LV9fkC2FA?aG@olu_48~*o*mQ~qIxsIUN)t|K>Z+Q10JfELH$fs
{kZ(8(x&-r`bQ3b%IJSN{HaTQDN`D+f8_9|jQ*FypR)Q#7Jtg>e^LEMvp@A|sUN2?)b)>=^VsE6(?K%%Urj%%=}<xaAoPP^?<3h8GibrLDI-
EZGxoiJqg~%$qk-=Q^)ufg<p^+~Fi<~GKMav)^mwSBi4_K+pE-vVrsjKnqA=6%WeEMu*!US~eEXg19~eI{exQD)f3N}657ZCT57ZCT57ZAs=w~
dWew_Okg^WLJzFNi~s;&0NA09CNF!uPvw|YL;?Z+Q}nkIB1^z%T=*W75IK1;pR=79NMtgWjaXZ{zAAKymj9ABN5r3*I*OzHMIvrs>9v<G1F*FH
au^S?fE|BXkw|3+?J|0{E?{}t>08`BT{+$ftn3}?+Fwgw)@FrLzac`$w+Dh>r^5F~gYe+TLZ>IXpmK>a}d0C-
>Voi!{5e+%Chp&u}JWrfAyVf?`O0W<d1;Cn&+K>YxyAE+OwpV@mPP(O3+@(BGzq8@yho7eyP#QI;Oj6W<6>!imYX3q7$%xMhc4-xu-
@iPW;zSoS`|N5NL{I4O0_3HD#vXJ>-
@V%gZW@SdB@bjq2&nfLH)XzNC&q(**(6Waaum2@#azgjt_;l8f#h<$F{Wm^8UF&}#^n=jPL!3UNRxp@FFGJ`DzSq1x3}~Mj_cHiiw>j8%c>f{*
^#k>T+d@PA0H~i?JEiyOXv5!u_Ce?ehQgdrH2}uX9r|7)#Y3Qepnd?<&y6Y)>IY5}fcm+O6Z>$XpWyL_hk)^iEC2YzH?03P?)qO>9)I}BT<d=Y
jz1i$m)&B)JO}Rt*6Mks9-^BR?~1Rj6!Pzte1miS?p({a|C-{J)VU$QQvdJz<=~g^mcJ#h#m<{r-p=`4B&gn0JgY}09-
_S+67eVaC3*h!ON&2O!lG9%q+q_t7c%7`TW4#DnoafmYts-fw7{bAmmjjMl+TL^N5{A4Z6*Kq_Vz8)ynTyTC12&A=Y{;Skbl#BtH<}ZdbG+TMC
CSqHRNRm&DTST*j=G-k4N>JmN%`2B_y{Bo&H7sKQC(eS3&bt$;*eR%c8th{;vkw@<&ymru>JX`PwRvsJKr-
d3ZkzwD#8^Z+P8q<wG9UXZ`TDxAi-fbC&_~Ye!+m$p0PIF#rGn0Khfb)$eve;=5kLC?(p3%kG+Qf>P~v<k|_&|JSDd>Lu^I`ttuJ{(q_0FjO>%
bWaW)V~R&k+&~_+K%{$??3zG(00000000000000000000000000015tj6V#ko#6a2{xBqej6Vbb00000@W0@H!T*B)1^){G000000000000000
000000000000O}H!?4;3&VL5u5BK}Mc$BaEeu+B6{r2jyFJArVyz7S{|D2M)Ro+s58W?{F000000N{VY|BB~-c}s-
(U+}*G00000000000000000000000000KfyrABNRVaQ+y77?MB69|8aX0002^U+}-+f5HEP{{;X500000000000000000000000000bu-LSnUM
okMV~g`OjheAy*I1^`mM!*71i*P^Ku-
`p~i}ZyqMkirho<FXeeq{r~^~0002~7yK{yUzq;|0000000000000000000000000000vN;}64XCpdqMKMctq;|~D<00000{4e-
l@W0@H!T$mP0000000000000000000000000%!D5;4hDYw$XhaB>hbj@9zuR?kT1ydydkgtg!sBcEnjTstMRw)$Ztyd{I}mqc~OS1gUnl$No>9
)zS$J=ze)LGAAhWW$RvlNJlk6SxsqS}wkYM-
)t^W!gtk?J?XyU5ko&n1wB*Is#N)R^w$9Gyt$5brLjISK|83DoAbt_Dzx~Jx`R#Ul7JmXQzYt|_%Ip2nf2I6c$!}ZoKicv?e)RGe@;Upp5c|6L
`C^n$RQcD*TF8s467u;kRhFMW7v=G7wI5wSqEZWaQJ$YdR+Xoa7ljoM{kr75BhPXn|MK!8%dfLPtH)WrE>-@LAI1JM_98jd$5-dAA4^`yi-
u9i=Su#iKECGsw^jZ>#dk*eqWtalCh`~C(&g{dY5iLM<?v#V|CW!#e!pMKM<u_}_1~z^QvO@~AB41!+gH*J`NeN-dHHt`P3&-
x55X^umX(bn@0UkQ8suf0`(c)UHsmj}SMnh`>Z^G9`iiCozu4E1L{air`x$RnhwbYX@}E+<VjhDjwY6*YFLJrQBJcARh`GOW?(f$+R>9l(qW7^
`>-
30i4f;G@Sti=vUc?`%y}i7U_VZ<I`RMI<pguw0x^4ZF_xS;A2eh~8wC6`@bB|d6h(FxUAG~mXz4p(A_KDxV>d3#$u%FG@KY~7oK7ZtR%Ovgd2h
wfO=Qq~pSE&Cf`Gc^}XKk-eMxR5sjZ~({=hKJ19<B8WHJTjkufaaQU;k*fvE(c1^GEWJ2J3U!=d-
cTr&RwKUo>w0Pd(o95_)XE!o+*_Ox%4AidRq3K97Aq#rPuVbJ*vw&u>xxh$T-
zpU+r#Ub9T(>)kK6ZF9Zx0I<)mYD3`q#ch2;=yTZT4{bwSE8Yct4t)-
N9%r9%J$jUO27M0ueB{3MGROMI_@eRkIc(M20(}nq{88=mDYdz&#geZPd!Dd9k3FC3CA9qy%>VB7Ic$je#2&7tPoU3XpWmB*gzFbGu~!+!i{7<
9$MuVwwz)^0-}ET@oa`UP_P^R~ZtUBYO)8drFZz7W{e7zQn<(u8_Brfx_=MBY=l60y8QAAh?DLnq?ps%AZ_sV`-
@nNA66|xdw>z;R=B`ifN~fnSxPf%P-
=`Lg@~Krk<;xzt`q8kR5P9)kx|FY4K5x^IFUlpQm+D{Ve`HcjBxLz9FY|AdMd!avEBRv~pC6A$gM6B{%Clr_r%S#Q)h*@svLLm1r~E>m?G&t(c
htX@uTkZ3*MDE$UH^=|9p6~-93*ea-
%u{Ayk(#3@~q18ENyu!`7+<*&tvf}52{abXp8bJo$|6?n#laA?cb3<%X_e&RQa+z`+mVps^O>O_&Vhc`)!r4@@4=40LGzXjrrwSu2bpPfGy;mR
}aUdE(Yi2NfiJ9007|L?VqEze~!WSPaXf61daI5tue%Z{PL`h{{+h)gXMQkeDVPLXZrdF000000002)(qB8)&f0Mz{+jaBj_}t2000000058fu
T>74ys`y<4FCWD00000rsJ<2D|ao}Uz4sB{51do000000Eq3c)l9-)%ay3SKO6it00000006)x?2K<i66|OR!f)t9x&IH<Ut`C&;`-
NH(Dg4~IAO=eCr|!`zm|vjYb5^;_x}L^000000NgLQ9tURKez~4~sUF7Y0&o0Y{;}%SBwxQ2f8{m|^1La}z4;fJHS%w!>)juyE`KQx!027b)by
O^07hzwk>$(o0RR91000000L+J(j~9x~wBpsv<x<b{U+MY&7%v0>000000000000000000000000000000000000000000000000000J8=6|8a
u*|9Iqa{~rJV000000000000000000000Dy79cpfJh&*PEDcpd-
%000000000000000000000000000000000000000000000000007zXbD;{^Br@yO%;KL7v#000000H)6>Hd!VgnSS(tRge1j@^4kWw&0Afmicm
->!g)@xebGSuH=`?RVCxfKNATW@~yme8CPj7p7M<I^7}%*N1E2}j$#u%f%kn!KCRyL<yFW*BHyw?EKPU2U8?1)?+fu#UIixn@~c%PUzbOT9#5y
^u~+!zvLl~qRO4E&Gq3zAON6+{K9}<S%Bfk^8>r$loV)W+l0+B(r;cBV&%W{~alMIS+CQ9ni{*B!{DrK1>g6vadG#DZD}P;=Wk1QPk2Novs&3A
bmvbf_68TyEUdnAWmHbJvIc4G@k)PG?rQBwdb>vrt{Hl;&wd73si_g~l$JJ(K!;2-)GDh4$P*k%)PTgY`IYC!`)p*l<&$Ew@%<z5ne%bn-
b5Zvn>%P48IOT`+dQB^}&_9Hl&xL$o^_1-<y!~WSnAXs2nP;ZsqGYpdlukr%CvTlMZ=ToJQoeZeYJdIuYRl`-
_E&2D<LU=`T}R$P&RFa{xVVUm4`bCA`Xo^O$lfmXLy-F6T=jPrsD4z(Qu-mI)(SBJp}l1pS(ubyMo!GVs-NigOh!D;LSFTnBsf9Q%R*C7<;m?d
{DfWTAB+65qh^$4F6<fMa<<h^VzhpQaFQr_W|r^PK;czo;YUhZGb|(NpJ4qaiz3VaK{ICv&9iiNhzW@2EkbL!jrw6k_475V`T<jp+*vFk<NE>f
fbJb-<cxyz&u*fA7*YLvLH#_k`soO)+6Gg&TDnuMaSQL-rLr=XU0x2TA8<_)yE<`LGgSG(1&b%26TR5P)O|Bzd9ql_CmSic0rhkJ-j__SZ(Lpf
gsPKnIEN~KABIgvmCpvdU?UXVl)o-
f2K56b=7kxrUWGViA@cX)S7j3{c{XN>K=t!BG4%s2Gy%*P;B71k*3S@mFhihzrs#fAoryU(A1kPzDVSW@r1FRQnW$xv=dl}Oc8%5^QT=3*)Q@H
Sq+>tVgz?p^7(Ypf;Og;{#CQ>5Jd#7)7|<ar8GBoU`T<vCS(<38urWPU`GF>5U=pf)Zh1d6|13y;%y{)U_L43B4D|!|>tYs*0pTB-
`e8)%b7wvid77b9|75<OhFZ7o{4Lk(p?<)%t)I5Ga11G=%7cr{l`N7xu6!Z>6EFVrvB(EBym2OA@JM0ksPUg-J}k-
pA<ds1svu&`pJj;sfN6pGU-LGbvQe^z`a$^T(mlFNK5+gQqo^hLQ;u}wU4YMm^Y?5mSpB?BO#Q$Nx&t$aWX;@#^)qrjIfCNysuc44FUS3hpnkv
=SvE|e@G(FMQT@#00(=&fe@2y$KVO4<->A$QY>cRW7*YLv-Lv|E`<2w{#Hd1;UHyd1-=klZ-MoxhknctJ*5axkMpQpvuznuH`U!WYFahIQD&;o
$L;Zm3s-G26{Vbt=?iZ+^3A<l%{7+Q(t7{V{^gSXt4#_a}lelCI^S?%MKr#Qzzljm%e?k3#>q1gLn1C@T5H#-
n%EnRW=F$+=&)dY*&#PgzKrgTLbBOrrRbv%D91f{m$W6Ys<g@-
#ac22U{<q~D%gWjE&w9CY&X?7Sdy0m<p>FiDa%JA)^{u(;qG544wXj?zFWQ5aUMHEc=KJz;t-
ws$b$QO)>kMjn@z3<yf_j}nx&C05yX8MWtNPiAO2`X&WBL2_zsyUjCH&m-OQSsJ`+c$MUc3I^-;;uB2|``-GDWorV7U!-
Aj|BRO?h#2ZSpcja|uG7yQU{^UQ)1@?zbP~5`?vQuYH>HufJ)^m+K1JUQ2mFayp&T&1R$41GK%$)+mM7np7_pC>I$tzm`jgR^OjgPS)2#y!zZx
r#wU#ZyL{G@_MmDTK?jN^T7O1O#E*GvzLN0!6q>KvOK5o9p1=Q9>e8%c-
<>O@}!cSvH?zN40L&RC3#K~<(z@pK|E@q9iFDIDuoqVm|DTn6c9Q8P)>Ro+}n4=t0<srDY%&89QtYs3Wd@iH{scDX!@a6K%oldq)njk9Z=HI6c
ANj?`OEdw50VgPFyy2stSwKc7S>^g$BA)eZ`dRBcD0hVv1Dy(@Fl5^N&^S8=ApHHU)B$$2NRFBe`HaZuSE$CTNQ(C@iAIL^H97AsvE&LN<U-
jG(b%8%*SLdrm#7!$M3`(QgA477V7_8#Fv>OA0rD>Ssa+rg~Had1Wz0Qz&Ewq-v5=>zxo2pHz%HdQ6-
TQ|qvpZe!2Hr%*uQ3WDgdQ7?i`P65e_a;HsnmyO!D=Blt@F+GNT#c37_)n(%m6+}5IfaJ1GM`5X&Cs<6hkkMe5ZLSK4UqN5N0h>|r2fA!A71jh
@HnQ}?xNJie5bdfQT(*(b&vf*gRy~9cuOJLVoVx<j<0z>vTQmi9HJ2^YRkoqS0^qXUseaQ#98a65`4dbm+20u<NJGy*u6$$##CTkV!l`X;dJ2f
M`MYe<A~e&3>VnZXKs8bHIHL*qgfw~T^`K>31w=G~hAW`S42--71vGR0Mv<4QhjW?&B9-
US6cDuo#8p64AB<0QWHy5Wx>H~QMNvTEJz!c2h~0?-
dMFJvC4+`;pr}b6Bn3n(&qFF87GD9)^s?D?6wpKIlZUf_pnxWzfEW~zqj|ywn~j0BQM1P2f<Xb@ivnT~rhsOC#f+|iPPEAzvsXZR?gq701WV=*
rhuplh2CH0eS4zm6+W(lBfDVHJN(2H(17zV<tXq6Q$Pb_I`FA(W-
w7Va3c0cRUq>1J|a#A(|1Rk?Nu$}WU%sfAG23L(OfF%o>^57J*Z5a4}Y4yOGTRve<hb{atbI?`3Gn$4t+AB`iUJeIuR96{7GrU?w}a;5Ocaq6>
b3K*Qr+?w*y3;S^*7o8*^sB259%!;6x9MZqSf#mqETAM_iAJd>nG31vE(mCB8)lb#e=Z#izFcnn%T{3g{GBK@9S!B3`7Ls)rQ&_8Re8DAv%J6V
#9nkKEz;i5Sv}t+1%Q=1P;*W8Y&QF=E&=!!|(lsEFc2d_u~aJd7%S9jA6O9@S)heja@b;07A&3i%T~Dw+Yo$p%MskL@%~k7^NF{x~s(1&?YjF4
7POV-vIWkSr8V6~Bs#j&IN`X5Q@bX&o>y2lHq4W2~=MB67Kov3Gb8M}B(O>M@h^zI&tgr_P~mp)i%sp}RnoFY{lA=3m%K+i-
_!$UG|IV#x9I$<=P$9Zi8^(9Qj-AAW_Kd69R4Ht3H}v}%KME-q0W(SE@_K#0(AqWr*qNW4NtlD~rbp>86NEdOXWH>?@ZcX-YdlMi*k7}WtAs3f
N1fW>y$piaQmngXAHYvT`g%&r!&#vua$01(;ow(%{W(nbC3;q!Yz<A+R;YQA1XQC_~jzFr&&zCVThcPjsb<mE0<@|Ot;`IidME)?=Q?<dCI-
242kVZrjONI=W~TbKQZul$w#x5|6}^|kcuFHOG6|2Lw%F1xq>%LJl6xyXCvtslJ$j36(e%9nK?P<};uZ2k2!iu||l(Jue@g7hGYkEY0WLlQ0Z%
MZpx{j5^P(n-iahlYUOD)-`5<Q*C|dSx_uDNK?tLRjnIWA>!;ehtk%P`+*x#Qcl0hws2ji9Q9EKC=8exct@OCDl)Cd20D%u-
n!BaT%(BDB@&|wJUr48(|j+;^jUMBCLJx)K2UO?fI3Ke<8jZ(0-~y-
B5l<RiNEY_7vXc!sOXtc~$;3v3_2sBTp^=ELm#8^z*LNY|Bu6K3qPi|L)!z$wJ!a+uQO@JgDt?7rXsGb=95ETq4S|F!_p2%L)qIKu87cs0w9Qp
OYR^0Yx9m=M4W4P~o2^_4X+&!H<P@j$gEcDthJW$JbX#G$%~{Q$}+V`5z`PN|b)2@?SadiFSgW!H2RuGC-
g<vS7|#Cd!Ll5d8QNEdQOWaES8V7y8MW{i_b2{7_k|3VI8Q7E$GoVe+5N@YO;cfFwlzhst{44eyl+7NPPg!RI1ezCaay5gPtkEZ)Ap_CJcP#Fz
I+Wpw%9b@^`+|A~J?RpV&sPe%f7nE(Fi+(dsqyGx$){ymzV4q4}pWg_qI-Eu_v&ir@3d|gpx+1(yxbweMOb@&nHvE_F`-
g&ph`L@zs_QqSP&fE+CUhvlZ_prSHBPk&A226vcKYd1d`0dB|7;98~yVOawMupG{Z#%ETs?|>|AK--q%hzjE1oq#&-
N`&#sn)3Af%4rqRC&){Oz!?;eE3OQtF~ouurjv%t_oJpMO|Hf!}{fNx$~=&4Qq9mPlvIgOr_dda?AJczq)&S^T>D9mAtaMb6GQym(=Ore^p;;4
nJ;chh63psXO-6Rj~Eb2$#JD%4^l;++l<Kr|bOEvX%nmTNP9EU-uE{-z><v!}fS(H2EE|JnXoej5-
<FU5mc{1*hHIY*XCdenZd>ti9rm)1EH`Bg!jv)j#RE4_NCsxX!1hyR|yxt9+Xqpvvz8+D~f-J_F<ft#jj=rk}(X?ePZr)fEs`{$>-
OFH<L<pPxHQ_5q&wrWa~)YKQjvgYv|+qZlXN6Bl{4jLVFrkn%L;{iYIc^#Fh9gteSIZ)m1tEcp&V&sg&8@U>P{4lPfafCt;E<X9BDNd73V8jwt
--Elm3ZF=jubF*@``3syTzd3P(E#u1HWGvb32ZM1^Hi}SV$s<qA-zZNpmfWXD%lgYpg0bX~Hybnd9k9w<43yaN_66W~&JM;228yLiQVkmF%;$N
8jAH9In*4^H)XnfWvC7kr<hVnz8+94(6fRHAzbEf@y#_7TOj!MW$?_qQq6;ERRRw*z4sMt{v$>8|d2V(ctp|Z~VxyCW>YOLqa_6q~F@LLgH<7$
s3Cn-6SRA=HYv#x1HmYqVozL&<_4@q&Udneksr*m&{Qc!Q3d(201~l@mD9BpA>a4|PjPm-nX<AyRaLX6@OVQ;rT%JpDouJwQPx+U63q=L-
d}*$qMoVeQFHQ2*x*Fa5<uwUg?n=H}e&Gc;<XNMBiV8Bd=SEwv>%VLZ%vqlL_&W0E#;(+CJKgr2D4OkAw`gmpGj!DA0Pv#sc^|sRyeE2>{g2`R
go;-W2Cm4yc+gV?%RLXsIJ`*D>W{Vwiaag<Zu$Ah^+T?n&hbU>0#j2zba6_m=VziiX?MuL^U<ClUKc3bE7*s2-
%k1Yxb@Sof6or@yKV%|?_jn%Xiv|YcyiBm_uZ4W@JuO~GJm4wPb~kQY`Re*6Q)#9KVY`z57qnHx2%l-
`MkRU?oL~6fzTPBpPSO05%TvL8@=*#YW;9x{d?@U{Qz|Zz@*I|inBoRE(&9y<$XEQ?nQThZuj4i&h^~#rX2mZmp|v!@^fnaaB}_o{V7C$z=Ty#
MDJ@*Xf@b-5&GddX7IU}KPQ%-^Kt8EPj<e#$9L{m!2!H4TB-rT)sFeI5AN@}Ywg1eBs(J~<WDO<r`HdsZ^otMObQF}=b7<Nl;`u3-
v`U@>G?m?y5)1Hy9cPBp7-UJ-#3HFA?k<Z-L=Xe>I-
(&52gMC)?)5xE0{lEp57PP{MirmFR0h1;&@*J@*ff&i)nriJHBAn_D^(kX0(YPdz!qZciH6SwH;IN*`9yi9r~k&6FVxXUm~&5{hDCTaAE$eL-
SW-XZCwS`JKw4Q$L(@YVesh^ap@Rnm}Vq4m!E-_q1TkelI78#vA%W&A(TEPOKl!Sp;pe?`;A8*Ig6e{NW?XC!d0F^XF3&YW}Fqvwi}*{Ih-ul;
7{OOmCr4l`>l7sGj8WxglRfi`HTJ>nlfgbIDeI+Y#>95BFDSyE;7$p?iF}Hu#`_?p*!wsPdz!AKgX`>W8}|lTdj<mh}_ZwV_Tz@HP`Io&>9(w!
B;Ybo19E6&>E1rTnhLn{|rs+~a=zhctvF=s<z#27lh)<8B~&vv76zBsiCZzJZKh)~wxQ)@$x8Qr6rCR|9tT?tRFbdd;KCTlp9A_UKQ){60028R
gvSr+aSU?jx35Vrhd3s2^hZnQG3w6HiN=EKh0BE_ti@V;7{DKP<_5Rp~Zol6HUhnlp@K&Y1Iesq@UDc6ea@1l>@lYyNP?!;Tb`57dvzy1JG6v3
p;fVE))LPfAlG*!xo5HzRmcInkR^8X^l<KkfXvNB#85&z;t-
p?=)4;lyY+bBcEj4FskG&HD=Q!Y=W@lB5()0_F2OYkOZoWzPblO2+)TyB9mk&&Q}Ai}}Od!Ld$ZIK!<sVE%N>pZ9rqUkT0oQqBdz`zpF`7V3Qo
{m|*}H1De#`D}?V_49Y{LAU&zyVvP5)K8H4leA+$G|QHAT>AnOGl3$QJsndcd;=M6L$x;*UZy16I%(z4$1Oj#eiCMMzi6p&{R`&LOwAugGk*pI
pSv3f3_i19^C!^;N89|_Gfv2#F<-DZ=}3jwPteG~B)F{&Q&`~P)X)1()Q`<XAIJMrr+50buVC-
X<V_9ozV^Q84C&feKUfrAKUD84q^%`TKQq@qv4{S=v*=@s>`gP?&>ymQ(YyBL8~T%6H1wy^g^sIn-Qcz!`on|D@6$j1vhWb&s$1`rp+C?+_Yc|
pp_*5t4HX*A`!dQWjO2aQ*N#}Ae3EygEn}KXhWx9E7d)i=K|^>b)>Xg$J>HthP=)q^`k9FOQ8S6cy{~;S@hDJUif6391?#mho%3@yfqiIE!t@p
h>Sv#c4TO1X-TZy?zHH@Zj_PdJk7wRjzy5vApmTgN?+Z)`Eci8Q{$nlpHR^5RaLeZh3;xi9&qVWz9(=aQ?`htb<E}rp@{sQOV_NV_t=Ada@1>-
$f4Eztv=;p0zF>7De_lp^Ld!pJ!7tk$o9_C<UA2z|zrY+!ps^*Z1X%EEK>ct+{bRwe`!|0gUwh{_yY@~rf0*6;G0IsM{Ibg%7yR107R51`8%}e
kzu=c^;+Ji~FCJKa_rx#Tf?tH2ID003VZkq`p8)l6)1g26F}yFEIK}(2Ecmsz_IC4vUmkC&x8Rpee!K<0Z0d)Z7yR<wB6m+YSM;Ml@W8-
?JTENx#cbAzb-^zlRQ{<h_yzp~^QY4&?$P_|S{q(@+k#&_R9_LzpK9bY57Q^UUT<4jD7=2C-
WMCP;1|>n)XyZ;&oJ+c5!8=y!7uN%uRTHi5WO$cf?s>z8f4vT={%_XA?gPUegSx2^i;uuSnzAa`k_}3R^7P+`{zBb`9mCxI$-
28k396pdTnPO3x0(zafSuI02to{8e4ME$$dr(e(|94dxF(i@C(G?8Y}LMH1E{5;Fq~4*cbdV%45MV_a0!uFYwUnN4L>n_2XFZ%evwY7W`sZ@C#
fq_%lRdVZpCv5-
j)?T>n_`>;Bcx6|TMGo~tSW7W`sZ@C#g3{oHQ7!C~H4sCR?~zp&sJ00is&QZMWh{|gI#(d!=ze!={?*!+3tSn!Ks!7qjdzraJ9KoQIyh6TUIt{
*J;1@kA0`GW<&Ea!JD_~og8EcgZWGh6jzGtsf&mm`0M1;4;m^$!;O@_Aoa@QY!=FE9zP;FraE@R~oQ1;0eTQ5XC&<nLVYt5^P@ATJjDx?@E^<e
f;BkkuD8d3i6-qSNzEIaI<#U+<Dq;=NQsNs)@_UmJNBiyAZ@<)D>v35NcDR(H3n?{ZhXD}QYirYYapk5ax-
{_bwqTVuBRTpAKskIVaVxy*C9(3an}((<CRga?!5CClaEAoJ)^Z8Kqcoxl2K-B&+_yv{#q%8Q3fUTnKA&$7l`9$7z0b9Wurrp)#4Y36-
#&W#DaEEzN#TU+?6(`U*<o4hBg0W;(8w)|Ud;;Vc%^|?enlI~aPDX{#mCg^0!1`jW1^;KQC)*Gf1daFUOx(}O9o4oVaXsE`UXd3e8^&ow2m+!n
ScLrxN0H*D5LH_^%pnsr$z^wVYS|aEl=pO(8006-
Lf&ByS&_BX1K>tAh008?3`Ue02{R902X77)DLH|Ji000000001w4gM4W00000002zhKY|wq00000004kXg*^ZO00000008(q@YVnT0000U0L*^
};ASoo?!N*30|0>jf&Kvi`Um<4fY_cFoG|Dg00000!2W^#1K=NF7odNje*l2}1N{R4fc}C00r%&RVEiHU&x|<xNiUJVBleuH_iOoJYqs}`?>Sp
DEz1MsRsKxmFW!WROBtDWSZQQ=)}-
<S00000+{o#{%`pG~000000N|Sb5xg(}00000003Mn>;V7(000000KngYw*~+J001x|OUX)8zVAGjKkMI@jTCi)`l+2;CxuDgD80<{Y?Wmz@tU
tP@euEXWWLNZ`F+;NwvZPO@r#gHuGV|WdcDtb_1#MS+Ac*dz7m@dc`uhIk)4oPox~&48*NsLN|LK>h~Gu((?%kmRqo~1S1rW%oN-
y+_5O4^ZRFo(zh0?)<o>Kyoby%^@mc1z-;0cw>apK9%h8h;->eFGzS(ds-
}_zFrG#aSiI??Sl;`wQKCRbTP0p6O0LxrA4e^pEl5L6n&}uuSd@4Dsf5Bq0kTcj9i?oSJK26^wXZiMgR`1`M@(L~rBDb6;x;RYK-+>*(v--ODR
(vnBmpd+ZbiEckD|S~($$eSt7gZJI?<-zatYE*_rBff}W_eM4%j);~NQp12gVU5R6Ntypee=i`LaWusim%t}<>9dAYkttJk@GM4`=%=|-
hO;6g`ALIuEjS8wSUXT?|O^+v-&7RD*2D1@ho-
zvJ3GpYhLBQuD@0CjQ0^`uOH16Mrl6;Rh1CF9V%w#aQOH*$fvN3KaN6Hiob?s|N6S!%73;ED(c}_zS}lRl-TzBg9-
WVRz8mG!(SUxe#=g5n+y3vK;=mJ6MH&snN7a6xsQX~%_sTx_z`q~WHm~4#RBVdD~cm}x=3IoH+^?tYoRU7zvpG?vg)g~R*zZx>)g6Mk$-
L#=#Uk<x3$4g`G9tw*YbHtr;&S^2bNu>s^qiaZdj=4X^{l}k_=He$v7oT%sD2GbP0X;laOPSW!Yu>mz&#IQaAK$P%S3Sp5i)<<b&Eo?p7`R-
*abvNjDeSm-3H~%%%>MStox_N=2pY8)@8GcA)dS?5|3DBvyryceIiCEG;Peq4fOj*J!SzQC4HsoO9-En~CT5$?BO%nN;>n5|-
al$$xwtLpQKhCQab!`tV_T>n@bGX9&AbIf2RiPfzT$4U^SI*psf<q*vg?STtqNgxa>-(@84dQ(%S4Jv~TMED!H)qB(@x8>QK2E^v~J-
?m34Z@o)G^%1EB<x^HTAw4XKWU!EbPe$ISWZcpx5o%-1<CzREP!g%+xhKc$vO}GW)LJHcsyEv6xhM0PtD}jYR3a+HWV)?*T4l%w|DJma-
f`D5w{>ud-nxTM=`(mHYY-)#=9-Lc79<C!5pD2B3Qy#9>&U$E<+k_6W&X$jZt3W;fDpF|`0Br)fU=U$PwW&FP%Z-
2?CD9B=MbVrEc<Ik_)*gNsshT1&v44M|Cohqr1jyj4n66r0Pf+?2(ffF-
c~S4BY>N=)Q&?z)d63Bt8L4NDPT&#npFYfJgCnkW&P(C1E{N7x&irYZpP0gmUm+R&SV|CBE>B6$R=a#nZ2y>bo!*MpCs6AOUAH-
^7hBXXwS$3<YBpH*QupjWEh-Te&O%aH}9g_^~qS0F`_Y7YNE+?T6ahe$pd+h$%RRiYm_CKd^O&xfXOXS_hH72t#BhYpJXZrJ-
Jw=cg7grxNTm3F)NvT2TjPrNkD6VJnZ9ddUaA<PyaXs`YlH-e>jF7MScA}^a6HWjA}rkp(E#c!_x0vfbWj~F<8L4r}ml-zUcydX30U9|H)E*i>
K1L0AH5T+<eOm@SX~-;t-Y#@SQkCE3j<10H0N<auptGCqLBnUX1^##xLf2e2>*%%UZuDS$}*_@6e4p{>K`zN}Av1{RFw?cU4E-
5;t31o=?>U3%od;+%UF5vo6SC^zlubtJvgsKv-mFc>E{xRAF}g+NQ@32;+lnX=i<5a6AJx8Cgdp^Q^yQ3I}bT{zs6g?|Oai?Y42NE>?xlG6wA)
_?L`Qef<<4ZU4*LMg9I)Cq;n&l{oz`pHtcLzmfnw>+!$3MrFtV=rZ=!_rKgTXA+zLWli%M=6^MJ);<6_H=e(1|0}a5F!)~yi#q^_ZvF;@;MxPA
1M;K|fKDp^>rqBTb*n!aFRz54*2XyNBv$D>b05w!{*w$SRZ;~moUQ7@Q&{GymtomoH2*80n5r|W;X%2vZmaoU&2DO)|5c=D{+?6fKM5iJlU#J1
?2|JL@geu<!fg6OfD+2b;O_0UY?5$eY@m`!Zd;Lb*;z$=<khnB{ufC_^XK;O^A9*AgalJ)dv_K<OfCrf#Os#Hom6T>wKko48g)S7<6dvRgXqu2
2Xx4Az=T=mUsyBSzLr6khDYY;WQO?&iQUio=+D1!?pAC5#ldgGb>?4q>-W%{fAJAgx7BWj-tee1|02L4$nEZ7X7q2={EN)3P8ye!+w(8Xen#W!
esg|=C;XETZn#s&lN|FYdY6J7^5&+Io9AD6>pycj8hPG7B3audoQv)m>IWsm45oWJg(Z;^C6UT7gSu};Yn{{Ovs)ZvcZlIC_3H^tdVimCzq!Hv
C7c76NgKTSOp!~~PZBp#WR;o){hoVVg6`Sdcay;ET6>>NrNKCB-Zt`d&S&{#SasR1UzvwL+w(SEes`9{fBC%;B5hoA|M&>pGsEy_?@2r-
G{NrWch^bQH2m2M;qrU%@aJZ0SC`+j;JO*<{$o=#Zu@!U)SygREm?R0=6e6JLB}F#2UKo$l<n8+X~FWrm!$?@dLOg4t{HtM=XljiV9D4ua8+j@
8L7bYHGG1G?k0gdf5BkU!d^NY!peCl?WJwlW?%K~TDP8XY&pKCz76c_M>G7K8OK;8hvxm~53aK70I%u(^GW0Pp83<f|NMtPl5#k_vg-cxi6zp~
Hh)TcY1`E$<~YOatL6UlS=LfP&4EGk{_~dG*tF+=>9p&5RF1qqyL0|m<NouR>G$sVpWf|!%HJE|r{?&d=Iw$?ozeWg+Xei$7i!;DKkvn=`}0z=
tTB`^@85r3&XG$dY%ayR)g~d+Bv9#H{chD!Yv7tg_(x53ksXsHW__19<3+Z<6EMzrSiI^6?PySjS@ivkhF){&O@By>x9Yk0w()Z%U451I<mFFE
U%E`7-=tbT(HSI7=|-
xAu{u}%VC|w7pVH<g8l`P~XqTe;oHX*Tce%Hljg2rRSmn}^PE56Hsqi;rLrZ%JI;CK}v~OMU#JD*_NnGtg$*X^JGP!V9@q1VP?ah?gTSs25@8#
b78#5QWc}&`s^rnAn#J7`97VY29?5$UO{V!5yT^V=4qEm|I;?AW1xpT0S&K^|>a$EB+zRJ?M`eAA3wf)wYYS^|K?$qJ%{VgAXIV=kK;~}gl3$|
S>w%dg%o@^@3qI`P{DUlleqodV9%XxjP(L%}r6Y{C46lqtUZGQ?6NyrBkNV$*F|5}7q>9&kkZvzkQ>9m#R{9<AL`P|7v`YP;@cYimSG3w3vtS4
ABeot*F%P(`C|2d$6rj*e_9d|8A{#?tSLwil(QJq;}fpY4CE7J*Arx)msF?8GnHkO*@&S&@WKU0ojYHT=XPs7SDsHt?=7}?Zh{FwBKQvtNzo*h
|tb4lCtzbvIbpTED)b;2UPV?7?7-
^=*U+0mgp>Lud(UujiMsY`{migRY}w(0wQDhAGAwU81dq<LbsXABt~OMAw4#_GP=YI`QE<cDw5TiZs`Vgut{eK%ShuF3E1I!JXj7OQ`SZoqo=J
vEj_UwvN$9_w>)_5B>yChDv2x!Kb*Ta}}<^z`CpP3PQxmj)*oY|f-NImeH$jnYvLOgcuAG|CPRl1qmaX}ECe5lkstOoy3;qxHa`-
_wXkI*qb}<20xsxpZKq-XrN)Dr#&ck;d*(*ULPOm@XZr`iHmtvnTh`T}zz?Kpwe^rPJ$X#>({UzWhC%tl}8dO;hUeN}HzhcT+sICRl9MYg&XeQ
{S#se%ID^hEH3Dd}H$IxAlCOHs!0yr{DhL`Q2IkD-DouEdCWhdw(sp(%9^_oP4?sG?0qLr_O=B@mx+mJqNWsJv!%5#aB{?{>oV^+<We-rL#r*j
Tj#8?Lf0UY2XH`@Nhr}N=1UY{!?RPZm6ELE_GfR1n0Xje#qM9DkqV2^o?F2RXT+uH-
3@AETOYUy!*Q^*L?b&Bzk6{Ht4J_!G}hr)9Z9Gqi;80NI-hY_F^`~G?IoLQ~jjT+gKVmbvo_=xTz9LXQxu))o(g-
qI6z0l}@vSsqF&Nn6~X?nq%7E-E_unYN{Dur8d%0cc+oqIGoUtdE@eX7`@ByspEXny!?J}m%bYR)4Kd#XP3Lio8$p|doIl6`tp0)$)>*n-
{tpKcPx|Z%kO>r&UoReb@|=h2vh|*F28r;5a;qqUw%J#tLI#$(&KyT`fcrLbADJAuX3#aWu5<(J0dnCjsHoTliyRfN7-
>dO~a^~5uh?me=b_$xl{A!S*xRoYSuJf;`DX}dz2I4*;DZIh4G(zS{2=OT+g%KPu~ERbV&OS_$?i`V+9U@9N_Y$H|^@_ZH|0;OYL>h#y!{TQ^)
<!(koW}C`UTATd%>|eja8|dPyxdG)~$X{_KqTrOZA2ISul^Tq*j)pZ(e~VEA*pXOB7jIoSVl>_BJuvwMm~)Bj3?y1!@mbKePT`(Jri1D$)C<6u
6$=U3_Tmt{!0`B-Z9zkK!I_rK=vb45KVq+>~@5$nS@|0`q;U+Qvd&;I#em+fEfsiE^A^JDP*FLxJhj_fVwcbN^A{`{~rVg6S-
JpPl?<3C|7Ew@yY)h~6-?<(fFOm_&-
7;%m?V)wtO=&7S{X}p4@w?CLeReGAHlew06m7=6`>42&A1eO|F`{R+?+w>?AiK{lF^xEw+okn)o*xMV2ODA)(7`6828vRKFTmxntj5n~dEQ^0R
qAhwui*49ZGA#b(NcG*Cf8mdNwdY^>L*bppzx?r>?)(dHE!Xoe!VbuyoPQB`gMiNb3vbKr&A&K1`-
GbB(3pSGS48dc(2n^R*43ZG=U=4M`4{B*8tvQj1n9!_?5Tg&o`lh?u4Z;~orE!7I4EVKWi_=E*Hwz0&PX(hxpYq5=2Cv^19GDl=?gqgcr6U~<>
+*jqvbWK(m2}~V|>q$2@aP8Vd%3DXnUSsM^m_d_s#$6+B0WQ9po`J4c%FzAN@3b&F2pj7V^(YQJ2%@Q&3(hI~LdLkD-UHxSeX4bYmR0dK+^8NB
0Hz)YzqRg4!`&fVULsyI%b(_ztzr3-
JDiNnQOb{QhHA*Xay^_IK68ZQJ)HvQaL;r(J_5pQYXi{TO^$QeTG~cYaQKkqt7D20E{1QzLJZk~Xecr5)7o^Y@gee0<ZpY-8r#N#h-
av~MrTM_`Jr6c+!-KyzTrguN7S$5wrR=kM?O{_}@`lTOh6=gXNp=Q3bj+<*SNC1M;OWV-*nt;W^-sPFpz^W7>vTk5BG|9N+up}7Bi-
$LwEP#G}o+<(4nA5`<dbOg0n4r^W2OM88=qMGXYU5)$C8-MSP@977W-SfZt0deLW|6`Ol?fAKCKUdY)A0L#TTW)Rd{`0x#-r_einEn|8{2p5
"""
COLORS, FRAMES = unpack(VIDEO)
