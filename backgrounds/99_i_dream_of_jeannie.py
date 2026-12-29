"""I Dream of Jeannie: the finale of a pixel music video, and dancing Jeannies on the round display.

The square display plays the pictures stored in VIDEO at the end of this file once. The round one shows
the title running around it, followed by Jeannie and her bottle.
"""
import base64
import math
import zlib

SHOW_TEXT = False

VIDEO_ROWS, VIDEO_COLS, VIDEO_FPS = 24, 48, 24
BEATS_PER_SECOND = 93.0 / 60   # steps of the dancers, in time with the song

LETTERS = {
    " ": [".", ".", ".", ".", "."],
    "A": ["###", "#.#", "###", "#.#", "#.#"],
    "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"],
    "F": ["###", "#..", "##.", "#..", "#.."],
    "I": ["#", "#", "#", "#", "#"],
    "J": ["..#", "..#", "..#", "#.#", "###"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#"],
    "O": ["###", "#.#", "#.#", "#.#", "###"],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
}
LINES = [("I DREAM OF JEANNIE", (255, 240, 250))]
SKY = [(70, 28, 110), (90, 36, 140), (120, 40, 140), (80, 30, 125)]

JEANNIE_COLORS = {"H": (240, 56, 140), "Y": (255, 224, 122), "S": (245, 198, 160), "B": (47, 98, 200), "R": (210, 42, 60), "P": (255, 134, 189), "L": (255, 200, 224), "G": (255, 200, 60)}
JEANNIE = [["..HYYH...",
            "..YYYYL..",
            "..SBSBL..",
            "..SSRSL..",
            "..RPPR...",
            ".LLLLLL..",
            "..GGGG...",
            ".PPPPPP..",
            ".PP..PP.."],
           ["..HYYH...",
            "S.YYYYL.S",
            "L.SBSBL.L",
            ".LSSRSLL.",
            "..RPPR...",
            "..RPPR...",
            "..GGGG...",
            ".PPPPPP..",
            "..PP.PP.."]]
BOTTLE_COLORS = {"G": (255, 200, 60), "V": (150, 80, 220), "P": (240, 56, 140), "L": (255, 200, 224)}
BOTTLE = [["...G...",
           "...G...",
           "...V...",
           "...P...",
           "..VVV..",
           ".PGPGP.",
           "VVVVVVV",
           ".PPPPP.",
           "..GGG.."],
          ["..LG...",
           ".L.L...",
           "...V...",
           "...P...",
           "..VVV..",
           ".PGPGP.",
           "VVVVVVV",
           ".PPPPP.",
           "..GGG.."]]
DANCERS = [[(JEANNIE_COLORS, JEANNIE), (BOTTLE_COLORS, BOTTLE)]]  # after each line: (colors, pictures)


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
    frame = FRAMES[max(0, min(len(FRAMES) - 1, int(into * VIDEO_FPS + 0.5)))]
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
c-ri}4}4VBnKynU_?grWCR?bPU?dbR1q!H;;ZI8cq-tq5?n~d*_xEaJi?zFMyQL(B+T<hqDcvn99jLp$vTd!bB2YtgXlIvn>szvfLjOdG0s>-
*MQf2*Qh3b*O)+YI=bZaz?*IEdlesf@W}Yu$a&zZ<&pr3tbH4X^p7ZC9y!pn+8@oqdxqGDNm64wBjPxW%dhQ+RSv}ITVx;GDBR!2HJs%tCSv2z
N)qfs1GWgQ}edDD~=U@DnKfl=aPR}dnf3@k)`@V4c;15qed++PNdZ4H0`G0=#eA_DrKGD;8>Z#{WcmL~aKl#sBe|q1mPqmHgsUO*0Kk{D-
`+vD|WaomBrxuL-=lqc!^Iq$`ZsgzRjr=G+@?_meN8QNdb4Rw$8F_5Z$fMW3v+<gdAN>8u53U)x_rFfB-!ioNCqt`t{ORkd^Iz)t-
Hxrl`)TVd|JnNTe}4VtpM3rJPrm;0&X(hycm0<C?6~Wt9bbFt-
`BkKA7AVHkFOp3_m#g%@t+kh{QL43f4t)8k5{~yy8Y;n?mGITufD*4wtw}=_Ld{buOCUa98R_zdb0WO6U(1}qWSqJmLKZ)%E6B12ey6X;NxH3-
~N^7+Lu4q{^jQ$U-s+|zuf!7FCW?VR|mF!sdwv_d$<1mzO8@%(xydEZ~oG+Hhu9|kKNL{>6-lyFZ<;qfA{O}-
u{dK^O@&<@Ufone&Xj3|Lv}azOeIOKmXJJv$SXZ-
|YJ5zv}wOr+4z7Z$ACAZ$ABhztQv4f9QGYo7;YR&+^W;1)a+m{l|BjlIw3wuDzw>8_mhqCpWj=_2inHe)vx}Z(04<|91EPc;steedKGO-
1xOm{&3YtAN<x`-)VbfecL1JTK{c%+ouy>|F^YwZM^TUhwuB^!{58BanYtvZ(I43$G-
Z+wy*qr%isO{k>%U&S^0y9{`N=T{p$bz?w6OYS@F<!zWhJF{iW;H{B1+xOCS5EFMRZyE#F(wvh179-
}{GU|9bbAH{A8b2b%xp{^l=yXU3+UtMBMJd+VcvfBD@vKJw3RELgwyQ_Ftv*?;}lTmI{x|G$4(|G7uje`4DDMQv;Tdh^=Gr@sA}FRc08r&j;<{
JZ~h+P7}_>9?=@mv4ORC#yc(dH15u=VvV1arOLdbJ`xBJ7@i*zgaVF^?mcNzI)QNFD*^n(RA<E{?~^;cgvd3{I7qy`G0=n3xC!2w~Ocg)s1)m<
)`Q0{;@fq`Pj6-t^eZ9^RK#j#y4*K;M~8Q-
1f=Oe5dZSoi{B0`bV!@vFKwh^A>$&&cZLxp7+I>b3S|3HD7q&tj~XHW^B^TrIS9m^okjutC{h+Mbl!l-#2AOO|0^=1y{Ux@_Q?5qnFOO<dO-Mm
6cVM3Nrf5Oz`DD&EA&(nDSZqww?F30Z*&^^iQSjbXNY`Z!`TLPoGT`ke|#oeM5d6`QH=BjBhO;XFi)SVS*$7O@W{Ol>L+=&7UyB|A{Mo`st_5<
>$hmprvo)i*FqG-
*e&1Guz7lApvK;fbIT1^iXw{_)iI7_|YLd{~^hL$T@un{woR~{HLF`@=bV3@}ElYxK}{s^DS+UhNoHtp1Rk9krDB8uROr?#gKw~-
GSx1o;fox0)art6E+PEy`hSp>G!6g8pr+C-
~Ae*(P)3a;rmJ}f0Ot<yMLniS5{UwF*=d+Cvu{NH}S6~>X@zaCzeeVpZsU2pXsMmPB(F)nJ<is{&$q)c>4X)(2<`hEB|dR{r)of*>B`ed^?@Ke
CinTBl0i!n@s6D@)e}?3_J7t&z?PN<m(rBg}|pj-T%{1^ADYWHpc()-~F>^&o-
Cy6@RJlKdtlM7W}hX`Zm7!#>AgEILP@eE_``r^@jKJo2>93`UVHTaSnU|`De}LLt6TS4?Xk_=iAb+H1lf|{@l4deTDx^m0zi+zf?f-
j{inYzoB8`Hx&NhFMnyx&(eWP!ROUJ`Q(t6{{NQzZ=};t^UIf3>ggYs^_pk@j}eJ<{wwwRzEtDaDEXfqnLBr`py_-QmP-Co`L#s7z-
=6n$Sa@!{O394^F}O{mi5xl*K7Es#I@IcG8U5r3tu(OKL1G#>XB)N;Lo%1)3k(y`t`ieTft8&&upT(<6i3yQeeX9(I4;u{o%fz{;*#UA&XUm?l
pl>^cYZDZ$Gg84h#%HoBN3q;%5M!70yq~2_Qp8J}5&*zIN&TKKZv_I<jc-kJ<hVr8h7M?$7aY1GrNR40Pej)_!ABR$|KG5-
>NWKS$5R0Y)fn=|#{7a$7gZJs^;~Lv<I9RNfOHgu(=*_C%n%OCS`<gBcAidUE0f^Z+F~V-
3>ei;vDffwa9yVgh8wm(IN=yNN)cx=ScRt38#)214zrfROfH1TfxF`V-6#AbnH**$%3^1VWJZPZ14mNa0Qp#Ly@61>|7-
&j9i~VIRsAn8fEwt8+H=X#jpNQuy=<VKC#vkAZ*>$n`L{e(W74ld*7ZpMc$i&|f~)T>_zqV2=Kj`G<f`zymopJ|x0~Oy3;+Vblqqvu71)J0T=K
!a&%41OlO;o&_x60|=z;fjtb;$VIO>#eYagGqtJB-k0#dg#S~9@QzM+k5X2@EMta~czH-WJkz&bkKOwc<P%hP2?PS6h@Mqsmk@I07Y@L!aP-gy
q)SmKtGXbE8o@6m#6y`fDl7PL12puhsIkN1eVsUwc6UyIy)WgLFJJTU$`lXDg}=iweV6<=dtdH+LY`4<-
5O+Kk|~$H%0YFpxR5G<6bS@Ei9f68Sx`!L2@ChV&c4Z?vK~N>Q3BzFYxHM_b9}}%`XdtZ;iu10rhN%c-
=&Y=J^CXy%JNdC*Z{;pQ?UGKQ<(BIFo5Kz0!|;v=f&Anx^`BHuXGmndrdY!fj}S-
=vfe&qIDbEa6%pDZ1=uSsDqF#K9!I6)o=BYOy1Xy^f~&qy&il=@5{{h_P+RL|B1|IqM}!IG2a-EF)OAQT4^`N%Lg#MEKEzksR`#}G~q5CJ>-
U;05ddcAlif)ZX@#FkIK&ga&@HvT!uvX2S4;FI#A*>D(MkI2q#hn8CO8+LzHH86LQvqvMkl~ZgxVU-fI$poFzaYlqlT$-
cP8LAe5Q#hUpAGeeah3ZcE?$4(%LF+gs+GoOOpG`s12^Bb}9L{1d@X!N}KhA385;z!2jA(bWS6nqW~QJ^dzJKXx?WesXMn!p3J!tgC<@%=t0P$
j(A(gQ>Qmst2}yG&KcV{hC;~(hs)$2e9R@_7?=T>Qf3wCo`T<bn&0!${rz%Ha{U`b{6uH$2|a)6Tr<l6u%4UWN>=GeAd+zWceWZ49icUEx%CeP
p(#V!By>y((ezpsLaD{a&_+@{#t*A{=xvxUsJOJ^4HQsnNrwGZ|X-
Gh2i$seCvwYUjsBpv%l6KR3j{|M{%GB6wtfb1CITaT1CN@PQbB@Ok+QUup;|o$x;R0KtttJ4GcuX=2V4@-
;Z;ux>!F>ktiHeu&!t5(kBoIgb>*?0~TtNpU=@`+-
kyDdnv3(BdG2UhfS=#eUtu7T(SYI_m*pa&FB6a{WZ}2HTr8!CFY#x(5)}t_z!_VAcRVuqc{OYuZlI$gypkR;$ugIqRPLYp`y(6Y%5?;{D(j&e)
lM|6Tqdth{pd6;6elXqqyI`+tJ@2aJv>%=ttpV$HgGxIjMl_WuTp!nGG*j?{7csO11k79FEt-
qPcs4UHDL#E36cNwu4`2r3n=@ef$hfN1vfTYc5g-tC)q#<;44JxD(L8pzJ?J$bTUavSnvcsEClMRpk3L?6+Io-YNL|JK3B?pBnW8JB9tWkY>@N
-^<!$yT1iIk~-
*@*b=gQzdZZD9JQ(m)076h8)FLF*o$qw4!`n=VzbzV(GrJmy|skqY!I^hEJ#_O1*z<&pEnnQKnRh0OSP9k$d<T=F8)KEPz7NT8T~2O@%jBO*1q
VZb@a&ko&Bj4)}Lzf_eUI@x2C}Ssq9ax81?#x-
sNNRr?mSE_NV0iE$~_N=oeHCxCvNlv=Z8%p<egrxTpeKGzqy%i*5YR0Q6q>XVw^lsa7_f4ak)oz}~!~TCaoL2|_6uZdiJ;y`YNPJGr(2RSg<?Q
AD88u>^wOLms%4n0dVg%=%;6oC>hd(S&QNitm7Y4~)0Nk=c40{qTcw=ud%em32K0?D}$rz6eLL&DhN5N*}4wrcaMu0)arthqhDvr)2!wqO-Fo{
zD*yL@mgSFFsQugLj~sLjyi3q#Qy6O{jVXnEz!?(02@qImIl_|8g9wP;m3VEce&HXWo2&3wl;Yf7Xe4GIcY3)0qGH`qMA8f{p*_&+vM3b?JfoU
jw=FzY5>D9LV&-Lu!Tx?M@H~6n4nF{^Sdl&RDE(4OIg1+H0=~`j9-
}q~Wl0=g#p@Rw;fd|IbyPYi@q+BF;Z2(;qYDoXS#&>T&u%zP+xysiM0{;hY?!?$u6U;PdS={=d1oyNUm+H1N+Yw({AzD=zSV;?L%F7xDbOCcip
qNngtu|E2KHoja@W|D*EUS(*MAQ-
0F8;w%UMUAAuBYs%&c{?|npU3Aj949~{+KmPl~iOScOo?WW)D=#|v?<eg?3|9`vVoLh!PE?+i>7P(<=t=$FrSI@?Bj<06#fHTRIDeYpi~YmHre
t}#8h`BAv7Md#cV%V8wEBYw_nxQ_-wqEq@^7PQzFJcj4~-
qD>>SJajg=KE>k|j}b_?!sV`HO%rk`$TajbKx!sm&utgoN9w~?Pz9Brg6T&Sg=8tNQd$@8;#h@UDYR7CLAloeV{Wo2WdS~^3EJI4xs=VDGDO4K
Ln>s5Xu(`Yr~z=g`y4y8JKzxTa==<Qt07PETEPYe$&t{IY4g;v9cc@3}O80KGzJo4Q0^lLbq9js5(NWPMNk*%7A3*!=kpHfO=c;#MBlKj+w;13
ViD5Ql87dJL8mZ+)hN-eIr?mBk%x;-
oRrUp`pp~h+an)%5&U*T|aTu;BUa$wrDfq|x`#>&Oqqf4<pE2iyTJj8}lHJqlUUnA2`)eLZcjo{aa602EU)5V@!QOSSHQ&-
j~>GO?YalPV#`F724jk+POU)dN?k{aSCVneb#(>oOyHyW*b=qX4bgdam-
=HiUf9ik#85WL&U&``kXr%yB#WcsWwqXxeae4@Sjc^ogr<@y$8c29<EX$}Q_rw9d(a{;6o4S*kY+V(gw8bziL;YUsUsJ1hU{4~d~J!~;kqCR|O
W3l~29{eG7W5}3s&-8sZuzYHY1VWCnH>0B#qSLPnD18DU|HyUpEC{Q9$kDya-kF9R-
LE0zA6}^Q6OtjP9Ya24mfq=`KDl26Lh0h{S$5sE82(sRUcM(IgJv<6Hlcu#v+z%@`Q{K&qqYU)`-
D1%tl<#jwzGNS&bOc4KYg)LXHV86eeaFJ5C70469QrMAoGVn$Qp(M2rCRZhf1<`CUg1@Uw}>%2c>T}l$1b|V?hGbhujleniT#a_~2aj``>fzen
kW3XXZ}9`B9iVWl$0npF4^u_h^XRF9M;sky$rW+*yYp>F>>M`UHX>igm%_p#c0ZV}ceBB7pSGep4eZC6N0i%^t(=Ay1!a^s+<l7lBaZ7)4-
sFFJiv4njeq*up<flRct_t<my_Y+ns~@avfUtEgxC!=B+5>&`l#@C-
Jb6UOil^@<Zh=YBbR4cT+QhKxxLWs?44uk^hSjYHh8#V$HW?iYbjv~r4K*M%<qFyj3A^9c6C4<nO5u<O!Y@SxqpFpF!PfU>zu0Gj;o9kv{ChJ*
jA;{Pw>P_{hi+G@Ye53?ly=L?nJ%#)Y=b7he1pOb~(=TA%ui0Sg@&h<^XFs1LDx2qIool7id^5p-
Xb()FiyxpV!XZU+>eSQ62A9qU0%yshbdI3N8tEcC_o*w!4v-0m}8$I2rCHDy|QNK(0xnJpaK0KUI()V&-hS-AP;V4I)Jn+veE+iIvx;u4sXUC?
-p5=DW&~W3kaaOl7HSC#ww7gu*@2IO2d*bmr)2(#4-eESpcyT<g?Wx<#ZJh#fzX%14bLXfG@(G-
Q0v}JfAmH=~1PcFnrRf;82q^qBl<oBGDGeJ>8Xsb&MTES=GoXGp)0#wk)EyN5ArOk#><P*|2|9fOAt$iUy&gS3>cMYB@}p?J^K5drZ=He}K)%C
rhfZf#%@fD)Nu$2Kz<9(SbNb$+2cnCu`Eknse&Zg+{K18P8m)V%SDaA7?$=OoUW2>)m96w0(&Xn%8MYmBHA;hKvDJyR3|;WNOp+S{p%4{V{XOh
OT9C{1Q><7z?g_==ehuf!{fef5eAg4DVD1;*oyyq#ih8?Wc87^Mr<TI-b<u(6XE7_p!Ow)k2KB!efcaxXU4ZE?E_m}N|Kk-
6&x(M@D{j@d!ZuzJrYy+uip+1kq7Kk_MLksW|GdU4I^h2qwk_io9m79L>etCn+jvDMXyX-
`I$rVT%qc3OhidfkiV_KE?OCuuOTXSLq{Pjb;b>#y!iD0S6ni#xA(65dr7>MaK;rv_W0i=<*~&(*=*@6C{G%jOw}9D(E|}9#|D}vuBoKmfzk=x
fio)EfZ1bZYd?(sy`B5i+Bb0AnlDZC(zUeZBP{jTC`nOsjXh9Ulk1FZwoqSProgokigbZKrOdu3)@FQ2f?^!&Fqx&_K&HOv{zH4TQ`=xm7#!uU
@yI<K!pFkj#0BB-8p<t1+hB|<Q%SIdi$p*jClkXMI8O~MsCwRWAPWXg#v={p<WKl?d_(q*{+@he!9DzV68s9Zw^C!#chv~VRzXS-QMK;F^<uLp
+l+E<h+gkW1o8cwL$rr}+2j(Ve=1&}aCdK?A5CTB1d*8Flk0RZ#XcU=#6!gY0M}8xcA9b@=qS?uh{=#Mh4Uj&Kf+i3M?uau?Tv?OF#Q~*HAcQJ
{kwf=uD2wT9_D7)Zm-(e)bx!UdGG(tn>l_>_<cUa!2!s*<%se@JmR(nlkcF{h7hiWR()?LSvQx?kI2vDk;U91QaMsh0=9wSOEPb_G-Twvf#$<;
Wg?|X-ez~|`L)lAT^OJ&gzf3bfGkbq@BXjQnb594pmbF*<Mf4mdgb4J$j8Xu8LIsV7CXo9DbT5MChsFJBj9O#??tVe|QO*3J-
gg3ltoH1gCuIH*iXOQQ|77{aUuu$is3vRSCFk%@Iwk{e=)+z@Vk;0W-MvFuNuNNEQ34?&gQhXy^a%tgqS@p-
gowc59~9sFjaWJ2J1utz;ya}8^gh9;&kNn7W?2{lrXPi+udn-~?HQu*524WfuK-
=ToVs6GeDAWC`;{&8#I;1k?kt%<<QNbLrHafZrpGf+pT<EGa^QaXjQ`2l{fZ*_SobTMKldxUd^W5*K%h5tq1{vMMLomF7d(^uMJRlb)t*Q5XB6
pE2Rxy$5ODa16?ph($fcNuv*7P|g@5qr)B0od7|oUYH5z_4-
LGiC?$;>z_7@&EBKc8+*hJm3;g_H2kkvfNvO73r+*6nC<RkZsKqyu$z#BUmrC%3N`UFB~{I4M0FBY)-
H59P>HKdsF8Ry<~R2<@drBGVpkv@SyC`#bNyu%r#Ul&mNxxxAK=Mn6OA4VpBVArL);De+dW}tA;I00pImjE>R3HsLWy@_Wy_^&Gd|1u6`%Y#0^
2INNb!z{`F`9kG4^W-HTxKc*5_~>)~&gjS|1(-<oT;G%nQ~J*N@LA^)^Ot|Na||(t-
?L6_uafe)s1HAlz4i6=dyV6M9r#LSu9JV)3pgz|W(?2t^xW6eBme%n-
1T$saLbbW1eU0K5)2V8dRA`Ld*x?{Ef^kdY+SgoZb6hSW`ACBA(3KU;h6;s&YoR--L>2<86IMZIIC-
H9P;1~v%0Zk+1RuEIBCx8@d^J#7u0EchK3d|j#KYDAw!&Vw#0pQ5DFsx6G!_;3#f<*B@+J$H2lK~E&Rirdi1rEF33vq?%|&W#@&mDiZrH7?;k8
EL<8XGtoJ>N91I+V`4CxoLGmz^Z+MxsSWo_1wgCJBX5mj=tD8Sj;0u)(*pu~n0kgKz2)IWC0wJX4V0M$M%RGI0$P=i+h0Xo4&8HuQ`;~HWM_t`
74GU4HS#0_3?tW>z7aA{=Kp+$+MloG#2%_J%^n)I^NFZbxc@6($%pdj$S2*$0X*T96{A1xS_UAKX`d0HN3d>L2fd&l!*f-
*PaQFofbJX9z)bUThwBVX+uF*E<&egVl^{Zc9`zwi|UzzaP&(57YSKYqm8h!V#RY-GJ-TtQdxNZIVMeEn|jrL#v`r2zX+OJ<!A^DHKsN=fp9u#
=-#rD-N&YnG6-~Ss0ia9;>o5KQP$HzZDQ{Xr4?d_|7bM@6%tGwSFQz7ZcjvW=?e=cljxLTmS{rdLRtHqHjuTO>K_w~K7fP?>e^~XLon{Qp;-
hLD3ubw3!c`xZ05+5Hu%>VJ<)26*N{lSmEF8Shsmu9@Q;*u3BUV7>H@#)76_%O#R{`-
a*eDnJ2uNQQ|Uw!=e3XbE)Up8aWqD8A#iH#5P%|{LV)i1Aziz8k-kj4iN9C-
9me!brpe_ZwYop;{(=uJ9b?Bo339yH;RFMOZ#zt6Yc|ET0YDIgCJU$0p4@}Wa&Rt|Ao!^wir|7e%|C)51Zg0SMn!-v&7C+^huRsQ$C-
`;+k#FOIR>eVX+1m`zLj{Ih}{Kq#o9F=_KfI9`0^xGBwO3pd;*vV50PV$Y8&kJ;%<oJMsQ&%WoT_OMR4Y_?v**<krfjFFVw+p_Ol(v!He(cn71
An{Z>q+Sw>bb<RR~$cn=FIjpX9WL>?H_pg<>TA8d!&Ez3YqS9&O3gEl7jNvn5OC2Q*yV;SFY#^kMtoM^Z+kbw6*2nB-
=6M&DhkpU=MhVZaaYx2E4%K=SK*BQvHuo9<=<RBxp<UrSv#e6haPh6_P&_$)8m!@-r@Y`N2yN+WbMwPdk#op~UzEZ}~y$&rGELpyg*al7DqT@-
r@Q`N2D2TS$ILenO4+Bl&Z&@`KJ1Qh;Uy^{3-
tM+YX|ahm*0L&yp01miNfUwHGU5_!OmK<isOa%jy4WCJdAe(?A<lK;<0{xvB1c|V(rlApOa|7#|j`5~P8%&JGq&qAP_v@xkaSNDSDM3EmjUon5
c{So7^{;cAD{RPhTLdnTvSowJzdB8ZfFhTM|@{>dPNrp^*E+FOS0zylK{9HiD&vuObjKj*$IEGdSr2LG_Kz??R`VdMDIq6AHBAYHQ`lHCtX50Y
;g2nv7%{nW5^9R!^GckYq0KB`n{9w$VBS`b-
NZR|l02hbt81GA!A7peU1M??=JOIVVnLiuEPwDV;BR{DUlb>Y3@&nMH?HS0=IIR4P!^+P%h8)bW8Kox~dS8hIQhpKv%g=^V;gkG;<mWP^{QNBM
@}tX%l%ESo`MH3UA58oQ75w2pe^CVTvk=*QH<SoJSMt-
1l%E4g`B{#XpXEsTS&o#S<w*HyL&}eDeLm9GW|W^^r2O<E<p<LLb;KY)S3%W8m7g6Ulb;=d$&cYz@$+*gKl70CvlJ;mpF_$|bI9bU87V)r1CXC
12Kkv5i2N{={3w#B$j@fz0Xr}uptSt#2v~j=f}1a<?G`$}bmgZCDL>6f`DqSVerEg2&k>{iTpfV?Ftq&e=DP+dKf5xMpDn-xH2HZ9DL=3g&_{I
nX~#6*4Ztq!Lgy0-7C!oulb-h@Sn@dh0m>npvz{G7X&|iT4`>F4!TbTmtPSQ5Yz9W!{DIBCNPA!2`g5?2WoG`YLzqAEV=>VD(ar!je-
!!Ip+|r~2-f^Lk~{NfLkaM6B|qOL`N@v_ti#IBI+*<YC~)~<X!$v!=>t@Ljug857@9CD-do80oX8I=O!>J9DL?D5^0N*rKkH!f)4_t3pCn#>j$
|M|9J`7`e#SxDE~@*e(D@`k-
qz1eIQh8=D?c}_!^zK0>o&sVM~gjU<>#g#<%gl==ZG464xRjr3siofgZB!ZU#jx+*`S=Sbx8TSX(LX4Zi35Che1vPkspaiG4jLz-
==F2?0`F^ngrhUH7;cGv!NvTgs>pXOCN@>>uWp9ps(zRddRq}XNOQ42&wt=eyI6#J<j~OX(Q77xn41Ufbt{w(AYE9{P|Hv-j_6g7Q^KSZ2qY7v
qO&nfuNZ`P{9h9`J)*QaPy(i`6NGC^}c3akL&u%RDNb>CO<DA<>w$$em;zppG6RTFv!nbsQ0Bd_c;Y7KWe)LH(x8iBjEH;W|>d&lV$nA_PpcdX
SOasEKvDb2a%s7Mt+#H{0z9WH_HR=%&q)vM9R;@Ncs5ztoiCaM;$mmRDSgIKab;|WZC5hk6pViJ%Ey*6#szB&;7eNpz_0X`GKwceAQew=Q57vx
3$6KXXeZg@m2|zpINhJ)hAi<GQ^})E?0f5&3D=7gB^0c=c`#&--Rht7W>Lin^}GsKz`)XA~!v1;=9Sub`Jg_<f^{Dey>4(T=i%3W_CoxsyV+NB
tKh3-@Xz6x^ovqevYWd6<B`w0Xx(=@4EbS`p8v+E!?qVAy9rcY*@I1H{I>&mD!;3!;tdBkn+Qj^20KfpEFsOpZUDC--?o-
6lUFx`=zz?IWS+79}up(N~yrhZ-c$|V&+WtA=O%f$q(c5qgYGuVb9W90<JoL_0`f^+PH3=pZv6$<!2p0ejKc&4|}*?%7>JzM-
B2b;BNdd&04w*BtI<ORi^EmgS3`><i~C;J={4AvX+kM^0UOV^=j5qT2GcB<!4EW$<G;*pWMsOI;i|C5b|?9SbnC#<mZ${er__z&lwlK0=xVSxX
aJxOy%bYM1CGK$j=d^{2WQk&k~IMT*H<uLCTM(UTv_;4~Fk6KO2zpvtjh|b0%QDBIFM*2srG|R!{vI4%aW8R(l>`182PC$ARxDKSy-
K#urXw4X;U})~n>`T!Jg1&Oq;P2bSN{b6*dFfAT(#0P}zHWO;dZ14cz*{wykR^XDcXzW%B~&HTB^VE!ER@V;i4&7VX1hlBa!<b4Urdfv^z+HCi
}gt;`=)gs%X_SD~L^1i%mAdC64Q87{A=8yM!n-
1oWr@54Y`C~9TGT{50OP2I~%_TD*D<x>@Idi5I<ma~QgO;ClIQh8=DL*W~@{<n!^amwBss&`0pN(Gfa|$azr(ERcVb25X^78|v{B-
y=cV?C!I3FlK%q%}WV1DrOBLwJ7@dtmdN6ODSr2O0zu>5!*p!dAzSbjFT%8%xNeb6L78$IObl$4)4Nq+G1(-E-
zEJ4c85|SU2{4}GTubYCEAC_hLvBsVO@^i{TepX~peokc|KOB_?m#XOHX9H4xHX!9^gPZ(x0Qs7nbOa<nGS+ye_~oZ6Xy*$nKR03IXMrX^ZlPy
4`B{Oqem08g;3hw(9OOrYlArfb6RZ4)*t3WHY*FRsNQUyml3uZAC;1VfXN>$XE<e{~O@6GSm^(Ury4I|6(&HI>w((EO*z<j^^20`H{qPgW=yL~
9ulzg8NPdC{JtO7kYLzeL<b?p`M^p(n`C(4-!?DQK^EzdhALiQqeoFoyrTko@9|e^kFF85o-1DAg`7s$k-qwt5N|ui`W99qE36`I!rXZ-_-gW7
&1E|xd7=sUcW@6Ygcut}|*m(|U*fXo*TEf8?aCv$*Q#4C>*X=CXjFXo^SErZgW30iCqYiuK`qMY%!j!(NedWs1^A1rrMSo!Q^hn;lV%#(QVmFI
n&#?EQN&Trb%Zcv+4D+VbQ<`4EU+J@u?O3=Yu@KDP{sHd5Y)8G3n&2fr8NKU^)?0Nqe;{+--
!{GJG(GFf)%;=R*z+{zZ~mlTw47e@$Ibjv3?R|o%`e;WFn^TxzS*HGYcAZJx!%i~aSi5R%o!i^M>A(M{_8&G&jw~*t`ubcr1>!O$B;hA{7Lh5b
EX5y#|%lzrujpw%@?x#Jb{#->s{qXlOVJFTrcFuMIJV%&5ge>rtjq(jaq(QN6OFZ*_0o3oj|bs*!kY_<B-0m{Mh;4^5elL`6(*-
@tO5?4|A5ECtT#`o@~m`3ODUR%MZt`aQWF%@baTCl?;?08{bEM?CE>UkB#pmKkj^zpW>1qZvnbTTW=L8Kc3dl3NQKDgpePBFQDY-
lp;SnN=AOHFAMdP9}C}Ceyr*H$&ZEaD?e_0lAltOpL^WoXGNCehheQB@gFBYn^pPQjFq1)5czp5yz-MaXJGQ9^1<?>r4N-
Kl@FF5D?eZIL&ytqvfMLjcII~GJnPgIiu{~1IAT87Lbshj=1&;RAF<$J;N}l1_@l`WIQXN;&t^pInYoxh*8|L-
#{xEgP8rRg*9+eK>A;#l9prtH{BS+taFL&T+~ns8xcodJ#=$><kRLX{F23H&0<y@D7$<!_()&Wl&-
G%p?$_PqLA+p4m7lbnbh^ulll*jg%a8U8DnC}fl%I|cD8Hkl=f0kvo{kP^`f}Lwk|j{Sw_MqAQlflu2gwgd8B%`Au<}zDko<Ho7x{64r}cx89~
XXFf~@kxtI!j!+Ot_zo?A`UQV{ZU3c`1kAML{l?GExY>@7c*H--Aj&*=F6U1gT^eY?uc{ETOPVT`3SMJqpLLCa4WPJYVtfj{0Oe>z-
Z&sh062$P>p0QoWYyng{GKP+SUIaSE=W9mu=$VujWnEV*h2gy&GAGrMZ&3O-
%{7eX3e#)@&GXW<*Weag{IxWkI{OH!tAy4^XHu+iPBR`uJ`Po78L-
Lck{Cqns*3SgA{7gW~&xC;GXF_=7hoR+XyVd!E%8%B1=N7g67@9ChPDao7Tk!`cKX!ib&X>?1>U|Fz+<M-
{k{eHC>m*4hN8GJ4xb(ccF88c;eW@{A1D|=w&uAe+&&k&@M}%>?XL#g9F8AC6KR{V>V@Zbj0;De%+&Fo%qa#}d63$l*7Q6YQziP0|;Z=iAc$hz
Bqw~H#>}t+9cYQ5#H)kAs-sgIoCpPnE4$}PbF=rgiA5U|p9oO@owi^tuF7;kP%)<9wLCl)I-
wI+DzK=QM%14<qIDzp#AZ+q81|vUnk@7RMAmj%z?IMrzqe>7$ezp{i{1{gxgvgKaMavNRNv98!AM1;gmtgrMKPKzvv*3Y0Ig+1Qz@B%Y{OATRP
=1(~{CK`?87e;vEkA~y_uR?P#(?GLXmQ97%MQO}<>&nY$<Iuj{LIqj2X+CoXG7)3dD3Z4<mZr^_PEH;BKP1Avvhrd<!4Kd<mYHs<wuR(g5}4?h
sBb?@?+!sTQhF*(?Rl+iTngT>=`RRvgdum?Abu;Csgvo(DI{oeQh?%&s@0ttb)qVW4b)#RerQJbD;8L<@>(8!kWI1{8;&Z^5e?Sm;4Y2RtbW^*
!5L%lTJ637(XzO`QvT=sN<f?aOO{$zx5L~^M_%*FXqtowaUx<VJ_y+oB+(9$AdC|EH7gBHGdpm^xgqZ-`D(cd~y2{zt>&Z-
*%BN^JmwtOAnyrC&fSD@^imfZ5}E=OqU-
9lAo*QvN>Y8`Q^*nVDd9_=7)Hz1k2AXE<a+mdGG=m@@*G=tgQ?vS68#Dz6(>P>}O^E^1}@B!=Umr<D`kd%1eIaBI^BOwRv5BR(Z<LW^VO-TdXz
@lb<bYi>f-
6l@R%POpzZ3mY>HTXFH_)FtGga#24<^v2bBKNPaeKSh!=uh7E?*=1G1=c|a&%wzCXI)?c=>Y{CSX{OB*+0qKL`WjkeX`9WAq>dST}lwsv(8bE#
o)R*nd09ii*@?|^yK>1<n%XU5pw0^V~EmxZOkoUZs<Y%Lo@uOHvVEIw4C6oLdbyo-Mn@&l73Q>MOTcYyg`mRB%{FG%TKZnG)XN3GL5=(9@^5R?
MM+|%RG(;;$B|ocH@!N59qbJ`iKVsbTQH1<-W><bTSmeZW$qhT-
d&v!l^tB~7I$(V4ia*MW22XY%#yuCY{4k{aFr@sj9LdiDsIxX&>&NXq@9y&B^`3XT{LJ-
u(XwLxm|wKKO8)@L4}foxAML~S0E_$#FY)4M_MZ0*$oIT&K)&Z4ZY^2(=oNpEa>dRR^P5h!N9Xd}fbzovmLG<cAEv+Qw20(qm9O=qMV^(rSH$w
eaPN7y@qGsh;okGkShn8to~=3Wvu9UNn$$9#LoAXtd%Ct|{H=VYY))%$uiCWfYJq72+J^PFvUT;<)7v>Vwam7rss5gAImhf7)dDTEX3eUZHA8@
J%~F0D{!%ssJ}CLEGs|l@KFBeXL;0ot)%Zbex7b%#!BO4X8Wa4vbsTf&@?Siqxyts952`!o$}i@WZ>iWK_?L?V=EURiIdk|YPwL}x`^Lt`2jxD
wJ08Ebyu7@kg3~YO2V8sYJP!W(zyt4l-~q99qu@Vyt%Ue)-ZkarhsrDF$K(OmTyxF*`SbbbzX*J6{xyQ$_~3>O$`=B)hxo-Gs*PQ9&E;a>$&<h
P-S6hlmnFDZp*P;hpKc-%36-zqQ1at(StK{yDET)E{)2N=!d%JMi-2DZ`(0h#B90l?FH-0?Zg`MGmJa`>s;aWG@<S4wRPp=r-
&cL@LvtUU`{?@@EmG(=3i^YK6wZg`U3*BrAGQ9&AFik<FRxm*Qk?pF!B?`x=^HjE6!kVg^3eqn72<$pUt4v}!1dSP*m#pd7bV0Y37p$5_<ZxDA
N}acm0PxK*}8Mtrd#j4^U)jC)MWt)e3U2pkmNt|$U=dytz5aa@{e1#a{jG%K6=wlH(sw?fINU_ic>btc<7;rHf?(35*1sv4s6{r?)V2j@PXsw-
t(SI#z|a~hWz`XhxGkhw)}DH)=RDsP`<px3=@CcxUE~a4)9C(fPjtbz#q3v;Qss71MK*dz#Vt|Nkyf^&+q@hcFzBkKNNoD{r7JN(f{<PSd9N{7
u@aJoxW%JLnP}&_ah^?G$VFW1e}vdSj*8riAc^fZ$d2aLXB9H%B&JbGRjvZU$?h35b-
IjNd5~rlEY*pj$ft=DKd)8MY3{5wYe$WNZ_|2QXt0>2pGi-M_r3Rzlao%rboh6(qT<K5-E;G=-
4XVoR<jJAqnuNMY43Gs~MYwIhga8w>p?ME@&4)`*!#pkkkXMnC$ZmwfJQtV&*s3Mt~(-!DP_B1$w;|O3=O)dQ-~9M;mL70c%6K2-
=skSS_|*XIxJr?#E><U02LfJ|aN%nPK`>s4|2iL`Gf4S;(aE+ewoqVH0mfoUMJ=rMnKqFnLTloWT8HF<^Wbx(sU}nGssT#DH<en!OvAvZF#?W>
Su%j)Cq%OyOVV8PG{XA@woV(h9usu|rd)T<9wo7aV~XODv}795hEUR$BqQ!F$Dkad84z?VKed>y_XtKPxRlpeiARCxOwQgN9ECnmG4hq6yx#61
le-Be-uP;D|wl9P&Kc{yq=;d<W=Dry@kC&ijWU0;@}zMQtKbxywO?j*Nm8Db9++ydA21YSrjNYmxkAzBHbUVa|LcFhXSX`HSTJ9!3JY7pQWLgr
PEzzCR*Dtv1NZ8daxd#OGNO$?J`YjK&~}z|+WC)rw?t1t@j~Pk;!lnv7EABlw#P@$4g*KYdK^%v&4zUWg)y<obkJIy-pWN+h4x7gCcdu(L*ryt
S0D^^>1#juc$+M#52&k;1I70rnq6a+h#Et5Pw_PbACrJd18}){=^Z@;;(sL=mW!AD+6K)#)KQ@Iv!i2H~utp{*TRiymepyo-
4HMe<&rIdNYjsFWf(tT;J*Xh!mXMcK_lk!zCA!zPla3KdW$fDfEJ_)Gz&7YX2;&?kkbFx1wLCZ}PwXET?dQjIf5vUUBD(e;;A+ea}+s;jGAkEy
Pnq|OnTG^twOSM4^gR<0!?t2{rA%HsRlH`TiF#abeawYKisb!mHhOx?Fh>~pd;Cdsu#SfsUG41aEKQL{K{Qj2r?lf(fnwJojfV)%2l!k;Ag&Le
BZQXkc=EiJ9`TKSRuv!cAbd{S$x<H+6et>s&)+j#obV*K-@mKJ5-
*6LR4&|T$fL|PTG=9ZRfF`ju+OKX*K&Wf1xP~VD*L*?bM=4MtchD(>Xi1`%d6^A+Bajxs(S+iyxs;zBp7GtveSa~c~%MS5<hb_Z^L}tWbXZc+%
tBuw6O}Q|oPYhG8RnlONQg&#@j9G`pwwBr2Dt^uxGu+lcl1od7yr|=!Yh&s@=PE4Mf?;x8wKD#hL#_<t+?dprMC7J6{&_}vpS`v5wA$sDvt}62
+0OSn=YPhGP5M^}hkX__9b`?cNsMAnkAF_@bKp1WANu&`^gd4{a;W*Ewjf3m-
pD{SYhCt5ax3+4awLdz#8?O~H^9^6&a#MvtY``|7!(=3e;rs+M~dP8M)H$n5fw@(edGwqPd-FC%VCr(kHQLjuWYdhU~!pD!JdY!pI{0bGnP1S_
aMFe2Bhk=vgIJYhSmeF%WpVcaWgw0155CVyj;Bo7@BeXW}g0KOr19m;x|wFSu&Y~^IPS#bl}`{RvXin-
zXhhVut<!rx)4+9H4ud{RuX<kVZD@PC9N4a493Lt;jqd*mdcyP2kLmC~wLwLB|C2)i?BSW6os-YjpN6l;t;AqyltAi@N#-
i&f}fcy?4>rtoV)W!l^tk*jYodl1U;dU>kl;(d+QsI%MUm+R@)f+|@>ZEZ}?4P-
#JG5!o}0hMxTYwz4gY=SZip+5<X{)Bh^jc}UmK@2F1j4p*pI7%jz)@2F1pP3IRp}UpU(vAezdVs;9NEqs4Nx;GG(FXQ7m1-
>O_aRaM4Z`QZlC6G`QK~`aPC;NPgjZTZG)gxT#Hk{=J35l1mXMP=UTW&&u$DrEWwt`oC_*`5c`ZUn<SSdFVI%pu!u+iYkjX5#5M8p(_$fJCXw-
t9tvO5fRh%QtYy2}~tOdAFK(69!N#4HCn5UFOVky@X*j90N*_UZKsbORjlzq<QpS3u$eP6RH|1zh2&2D$C&moaM$D7MH4~tcttIT9|pUs6U*WJ
2W2j9)^@s-!AE?>;JPaU@HGG5viMfQ#?JFVh8L+q<^Yz0d6c!tBiS*B;Urat1kgeB;#?sE<-
&u}<_(>@JOQDo1^ass$7=USEfX<K1^I>48)4v$AyC{Mvif#<*QYIDikTS%H5#uIVa=aO2r{?Zx~f4Q?c6OnJx*<>-HlzomCv+@?577L%H-
>hRfO6JpYa^+1qt&U}2<43f8&M&?ZBW5mJZnG=IKF1LV<;q)heD`UPHdLEEee1q7-#&~--B&w`Diqd;^(+TdWLDY=a-
=)hKde{=_T<lv&&o1)NGBO-7(~Kak~uhi-d5X+6jRHHu%fF%`L3FlQFGa-
PS)pEq%`kBL0onucUh|qX&WW?sDO>2j1A??UyzgIZjDG0-`MO9`V7}fjm2l}5=M{e>PZg!Y`tG<Cs}K2I@F`}o5_`Nsx61A>+iI-w_mzzm)vTd
q_SG{eN10CsJ*>%(<c5^OS|am+9Z$M#96Ho<34raAf_)8)Y39Z^mOs9)>g@Cm)TMGvGl@0)yg74oG(w>qOsarn7XjfBpIDi76MZFtreUvy1J@$
R&`5xtFo|<%ywjw!jDu`h(&^0V{DS>=@QEYwJ5BXmRN<luZ@+na<Onwi&zk-VvFF%DnwTo|E@(@&Sz3fD~pvY`?Q6FCbibe<0?3v^ZWSTR=J#y
TrQ|NR$DIiRkYMH$*ZW4{6pnpPDCuGt>UAw%3GRiYt@x~MCVn7SU8Ap9h#x8*rWGk#h7G?<%0Bm6)~|A&|&dzRKc&UV&#erRa>P_rx2OfR`!X-
n8J^#s}M1fL$$9<n}5N7R~h=h)bv@E0Mlnt$XJZ}{!@O&Dt%^!vYL>(?oYb5%GG!*^DpGS88hU<KC_HV0-
1W3)SU_K80CN&a)qB6%+lADFh+{h<Q3k*gG~qJREu<9mtp;%bpMyiYm&R0Ot~?z()-dpI}%{U&dMBwd~1IM6DW$5+*3@Sc~v~7S|n^Yj8;-
Dcu$Q$Ae5kHM40oi9<PT?1Q6+Q8yf90`r5SRHW)Y}T&_v}R!xLyp4cR%&)Sp$>3><WRIT)5J9WCtG%S7G8qc}Y-Ms!rgr#{(2YZVt-
<CAwK8>gRHk&S%G_))Vo}A)t?Q~buXg20Z>zsG$V0TJG<7pl2F+*M}l<%62`PX>r+8O!+u95V2&Bmy+<hjhx*V3pBVt{=FZ@YL_Z-*{+$L<?-
jSYLZdqhveJ|#Xq?LZs1C^ocidgDH_cM90Ns?7o~7V>K(Gnr7Bbtt=)$v)@88HPx7i#?5Mr)<e^vY21tpcB>+c#<bIBV~(}q`xyl;W^K*u%}_>
)p~qq7C2>oMYFf~Rj@SAI_ILC+0&?~)p)hGITz*ncg?1g>AXG>!Dr6j8S|#_s^r=|Mm3Hp-
?f<UfaD$4CtcJUZ6P&{S|^cLqs}6zZBhQ1DGhy%A0>8ddh>=hOCx3+9H~X3l?b!Ba;4+XX=u^uS<G$#Rq2syn?W;6iPoC=4r!=s{5U4>l!nH0n
qlFz{*TUch#fo5((sBgCq^eSk#OoBJ-S1aOP3d7AQP!AmSQixJ`Dos?$W&{?}_R|;b}I?-
|`zSnBiO<sw;VFagk!aQmR!&`aD3Y404(2OqWQZ>PFTDfdHwUS|r*?bYK0)X%%^WpHugJdKLLJ)O`+F6De6&k#|~IK8+w(|53Wj)m7vj_Sw+Z+
+vGFw>7t_`<!k??Pd1Wf}HkA#AHERSO2MH&MN{b5neTlte@Pt&jISHI<+xNGRnRR=X1y?vP0Ba-
)FpXhe)&*S&lgsk$n|;=g6`Kr^R@jRs~9bWs4$vtt{^niDqsS?2BXlA6M53tT$PEN;)mIVcr)p35xwKI$m$qQQo4n$!VX{6|^XC(J?K}(W>op<
jVmzlWf^>c~ee{!*{KoZ`N^oi;nA?b(&d=!&`J(T;HtIs*d8Ru*;;=n{q_B+PeIP)4rmzvz*?dGs{(e92eUtsyFKpipxic6wg&fsHT-
{1GEi)c8;~=re{8rMOGqIqX@Zs$2Zl2oZPNRFkfadlM!l7c|#1D(`<|v3R_{*(2o#Rd*sc4FPt2qd+Q5(geJYrd%6B?MS5XWeYCJH3qF(MYc0Q
-KAWu8FfLi&rw4VlRpDd$nPLWhI@MUroSm4qr#7aik!HngDOA;_ue`#x6^m8bF350hTh2nQmZVX^h(YG7j`^b2LGB#;fILoATTnMC8@Y{99cMX
w3sPxVQ;|~0e1z_Iel9LjbY&5tR-50;ii{?0zv0iLE7wWJ{%bX<YWEIxTW5Pj-RGPO_YU}Wr^|KfY*+U=@%0Y)h&4Md9qMhk4*O=cv%TC<#;y8
3C%$6`e6`qD?r_6eS&P;IZya$@p}2hZ8_Qi9+Y%dcmMNeEK98$qk0QpScE6jJmVtG@M@&hGg*C|Q%K4(m;jnvybB`iG9^^Z!pVao~nn$0oTt~y
U&ux8<7KitCwYGR9FGf4J1NQ0Gf-
>4U;;_#VfsTL{v14VlbA>58%D!?(3rmh(HjW3@_SHI?9CEaCt^Yp7U=k(WXV$^yR{K8P0Ah!1?>~(>z7th7tF&b_%m+x=4=9h>-
*s9Zi`CkbNZVfa_n&I}9P6m*U8kDS;_yyXlkEZ?{p|Rz(;3YEPE<=`1v>sYJL4NLFWI6gTN&J*u$D!PS>`RMjXGxMd8LuVCtQSTUg4WHk!+<D$
-+^H*B$34;2Ozu)sB=<<&9AB6z8Kh6t8!SP}41}2U#Q|6PZ97H0p#R*{#rFeY<zaY#jnUeM<8NjaD}%xvsEbPQ$PgN2`_Pl7@(oZW3!ZJACK3{
<GXl*%p{~PDA0juK#RF!z&K$^_>!4Zt*Qxh1aUD|6J?zU7KO2wz7t@cC$H{qorZtr`LaOHXopTX9?&?UZg@<*O}SAYcZ#x@oF7vfh~=6bh=hs|
JnGRwup3kUrgiKqt4~EF<Tl&UZr(~4X4Ppf#(!=&TReX8J1l|xBfH2pB|kVO%If?6iI{%CD4;bsGB9L7atiFExW#$vUif}f;VPp0}-
w7?s7{*eNWgXxA%Xwm~*A^B-Qf%FQ+s#p7Nfq7RT=_r<56Yf7h2YUwwC1i_>>TXz%}0-`!>6t7(`HP<cw{f1CN*)bCoYX$YPiU|3-`jU3aE0}-
9aJ2|BhTCKCJ`s2C^mimq_`}@C`<2%G=d7N^VKc!@34Ks_2%%XyMHqxyk<e{cTvR-o|!1z)2TSq>})OfDtpR+Eatadko#{Z-
d8}(I2MloV2i&q}W%E<wPM~YJN-
{RQ6e}7NUFbCiM?Qf4AJ0>>X8Xi7(?(EsKZw*Tv5a2si{(i|HcICgN@Rc<8>j$X(V=AB1&z>9JB=$@GQOVh_K<t0*7r&4PNd7s6|JtryYVt=Vf
B1zLUJ(4ZHXT@J=dW4w+OF4><ez@}X^sDs<gaULdZw%E@|v1s!>_&e+VHuW%P+rt+09L<rlz+JTz+}Ym@!YU<MgI4Mmg#7{cj!M{4TLsQzQ86B
z+k#L(b<rySk!XO@hxkUCS<SZ|B*0ZOoW4?VR7#G|<$<`R&V=?b^kUeXFLXhH+XGKY`%vT2|BEzE0tb^zUxsSjM-OEgN%6<c;(BS3E;+z4e0FS
XNW>6z4zx{2h0E<tuj_`vvEmT66N`0}niK>MefNM~}X6eE06%Pjh}n-
|j#D@y!hz4z;a&>$Pt@{~Rl?s?hj<S5<ZUsZXC>diH3~ap8Zx%=w4=mi;k#SzBB0mUY8tpMRbWRJ~Pk?0KH%sWnx<Z+`Ihw?z6qJryU|VzyH9`
`7?`u(!8&nDgJo*pc#z-#)+e>{8A@a^zXgpT_wIDk}Ey^k3%r@9XQ^v*+2~-k#xU2j6(3uc}J$Ma5aucI4S-
JC7efIPHYsGuHR=%e*|<g$u7#AL%>1|ES=%?%c9<>u;Zbe%jf$&TZVdX5*)iA3r|r#DN1xj$HKTKfgV;XZR@RUtqn5dynp)_6Fx~y?o2oWAA$7
;PDR(Y}{D(Ey+Ld^3ms?-7onkdM@Yu{f7?q?B74|%rnn)Zk@1Y%P$rFns3#tdGN%E69Y$&_B{K%<R2aGdGW=)d!wA+^D58I8(X&2?A-
ZV$v^w8Z(ZKe!P6f;di3b?&qw#{`Sq_k|J7G7T$soCuL}PC_iy3(+4{^g11C;=Yt5Q@9pZq4oPOlUyg&039C%C6FU-4e_^?R-
?)&e*zh>*!EpPDjkALf1->TvKn~xuSn_upqCI4-~Un%+f_rEImTR86L89RQwV-
1Jk9~Z^L*(*4I;>3NNe_`6RX%idvO>9^?cI?unOYh&euVLT5j<&Y8D?8d6CN?xooIZWJ;P0ErS)99arQkPAoH%jp*ojM*PL%wKZEX{;yprz|Ur
b-IZ~AnFGBFktKMLeFKa*hD_VeFl-w_A|0wE;0oU%_SU^F53qYprz0E3&ARQ3rN_kYnd`wDd*AUj>!?k>yzFZyJx3v(6w_6Y1l9KpTP7clez?s
Z`>um{Iydr)lQ)gMD0@m!eN%*BS!fDq{Q&eeVh1OlOi?VPL~&=gR{4-0$|ocdvWcDf994v-JU*~<_ASz!Ne7{8A@B!A>^c@dxu(-
`|Bw{7~M`Qdyveb01^-_wV>TbFyibkYU;G1&>)VY@u|v+NHt@j2QLfsiRsdJ;xZScgC$5D2;TrwSu(?B-
A1oTco$`BPm@RC5Rf0)ap%9lI!N2Lx(C+ze0sbpd#GUdP)%UC7L%_^-
b$@H*m%dpR)lHEazk`_s2i5AxQY_|&I9bpmz7qhV@St%lEl5a{*Zq5TjDexUd>fj|g7GSQzs$iaep_Bi*aZ|DCo*uH%`-
LRr}w6Yd|My2z`EV+Gd{+IW7X8ZVOZ~x9|{Bu5iF&h8u3mX5NMbP+XLXmnd<aiMX1oFQK!QedtVi_C0JzGHCf2DxxkJJiS_{@dh<ivlEfj?W>z
EU|Loqny{R_J%9vm^LT8eQSnI`Em1uP5KyWaBHDlAp8HPa|Juhbf<KV}T@JxoF#dCqDDv{~p8kY{Rzk1Uy@3-
=z@W^}M`Xg+ANB<G;^dtmOaVml>O;@!w_TtNG`@reCbu{}&6sAhJFH|Cs#6iClmB<Y_ojXpxmK66X7l$!xvrU47g&O!N1o`9gnG{xQB^<16_WR
Zh>(Y=ysF@c99?YX12he$RW}rBymM+rYn4&(D>-HYogB$$t-kUporE-
U^uBQfz$f{(ABCR_4ZkkAXkiz`xSSClCk(LM{;c!NKa7A7|KO)UV^O*CTH1Xcyte{Cr&iGv?<G4h-EX&g?a+N6tkJ4$0-
qmnTt2JQb$u_G!asKnV1DZ_s`Sglq%ce>6R$7eK3d5(oq*xW%Yl_wR|h?B7F$Nhn5u$NZ>t!zU2Ij`@-
EFEIHDdj7?l?KnQN`|E@N>WEOyzqr}(84zgx1%W{J4<Sp)+7cRhnWIW;ba;Z|KLi3H^q5XXKp+qZ1VW+VR{{vS;S-
2J<IKO3>(68IBiElt&_g!2v`+wa#Qrc<w|5yn0|Ko-Pbg?ir0f$ygr=Y)rl|C>YiQiu1dbca@y~92xAD&*TJtb3<Db1i<Db1i<DUrx0)apv5D4
%!G(6VaV1E4B2EKjG4dWUezH4YS`K{5>YDnH^jSeMK^3%BHhT9q)4(?JDcE5|;b+_RU%bFWH-ow&sb6D26*m$!-
yg9|#*>WZ4<+e3C()>1!e>3-
)G=8}kUyjs0q3{Kf9dqJ~@r3d)PTbD6pOB~FM6v!xxx*SAVmzVBKe2tg&X?<Nl$+M*m~F_<l}g6NVWP?@`C;XrYhoyTWlfB7t&#?`=7t+zZ#CI
kbAtia+^9A32?PRx5EP2yJ%+YEdhapPPJQ$~_Kzjb+~qeB2-
in1*MIizqi;0*RdDM+o3mfw>pzzpJ_7=+|4bkd2m}IwP^5lV)(!}243awL2TaFjrz^-
YLa)p5&zLbk*%<%amVs~Oww}D(9QN(oKjpN$ue!RrfX6?7!0;ImX#6vwFacgar!Axx&`9@?KqzUrt>Kd;`-
f1{{#0S~TV?p3Q}F%*U)zU3AP@)yLRRdetQ`=j1%Y^v{9yrjb`In1p8)5gZfra(*MENW$1wg0)+pA0z5^ZslIuUC)?1#weL5yUgImj)r~9c-
eF_)<c@&eKpd(9-!JmcJe<lzJ1Og$aXrm$^WW^84TKpN6&dphJ`!ZZ}9=t}Pl78scNCeEkFr(n+UzkDjFY<c5H2;DSG#V-
UgdmXZH8+}^_}*)7Fz}ii?rU@~=Dg;Hjjv=%ewx<YFs{+Tluxg<HH>R?823Bzng4#TH8(U^*2FlwQX#H<*}zlRtYFN(hQ`vBD-
}NfweeQvfLs5|m!A~B+BE*H%ze!bPUPE3k*zjKWG6Jf<C+^QS0?$k<coyGdL6f#*4$v`H8*P2{EI4g>#cIVj$1{Qb6pcd;mb8Kl>D$;!E0#Ts#
WTM*4!}iwfj4&H9FkZ+<1?XPaxzE%P9K<0-<Puf6wW1m;LmfQ^IHw`oY2Km>*}@W7LQ7*Xt2CcJ#{-aptqj4$JlDpV|%Mi-p_e`t#rw+?R><=f
UiyOpP<c?UW>U*HAYsiJ^;pJcY?l&<57B;Lk$q&l3m)0s)6Ye=ngN|BT7cy&MR8K#YGzWq-
|f9N%TSsvAxSpv;*^!&KdFHGBpH8vjfnNZ{i_xOfqPKp>F*5Q0P2me9z{993GQBUmgY{UHzt*#)ZqD~$R>!-fbU!ae~6-
S7!SpmFAXa{XsaezLLtvljxM+tnw4IwDl-KaVwh1_WCFnLzN79P+;i1OkB&b~FVYF-
4`1T|?uGP2jk(9RKXbcN_m4mNgIY<DZwI#y>A*><)}CCgMNS_e{r)f5w2PyL>s){&@;{f<Qszp9us4fj|g5mQoQAg2f?@5rIPrUJ*ESXzg0Q{o
exW{+9&!emDLhKmLe;{|etfeY(Q`Zv+1&$saNB75ZA99gY6q2Kw5yZv59?bLJni^6La%ImG$v{#$OVe7XIS+#ZqJ3cpT4)AZ@no78RNey8oV3c
smonX+x%Z`>Y99~*t)HI8L<=?tl9zNBX7O^$019h$uUm5+b?<9FZPc^Rkw;)!<#pMLsjdBHEe^e2IrB!8s0cg&bE*K+>)_3J-
AnZ;tA$+KtA{^E%TT3eSa(fE@&H2&l>Y}?B(OaA12v9~%qlS|Jo{lybiXIuAa{K@<HKb1duA7k6<IG-Od`Pi`|J3Dvt^q+sCs_j^-
&VTjQS9Sj6JxcoG1jmjY6Z~mspMR#ct<{Ck1fLhsE9=*Hc6RREdHJgc55DV}2RWXUclf23M2Wn~Z}C;-<>k@nN`dmLs;XA4TD5o8s-
v9$#=CyG@wN%K-
FETC7hm<k4}NgmxV_`X@!tx+YvlrkUnTifl7I2WjeA}APqn7`(az2nUwm=knP)D(?KWS&lAl$t^7P+$Q1Wk+{Be>$PV%GCR?cr-xl-kKcHS@f9
q#;=?(XiLE6XLHgY&=0`TPWuf3f6`ll+f-<Rj7O0)a~|;oAy-)xLcV`}W<Y;3EPmUv3-
u`~d#bu#aywG;pp;7YBSqrGMljix!Pxi^hymx5dv#T(|Qkd~ag;r~~G)UMzp}EpYnU6^yM|i{h_f2jC~TRD3MQ@|!Cl+*pkN=f5vo&TjXhZPT|
ZDp)L;O#aN9pGF0%5b3iv2FnmXL5%hF@k~_!`K<Q>V;A;<i)Xjw_p;qbkHQYvEBMjfY&WJ3Av(d&i;sFRz20yXF!@9RbAt1N4^Ez~PH^sO{x3{
;lNB<0d$C8Xz_C~4_xe6j(06CsHtZ3&;WlGa<Ovb7iFxt|h2<Cnh_Mt~J0HVmIWU0SGxQ0w0Qnj~mIkjGK&~g)cAYJKPXoxJC_V<zHd}`L)Ms?
V{q_gMHQPV?p(nuFKcmSSp&$f^>raYx!v!dnZviqpV447dP9Ri46(G<FxC5pO(0t$tGy#I~3*7+=*#9aD2P|~{)I5xy$Z!!#PgY#I>i}F&-
drIhr5T?5E&;bMpA&HUVm`#7l5PDm4)+Y5Ib%2=CasL59DCz@f-?iw1~2)Sx#niTMrW*#vD<H-
KOf{!RqUNI<w9S~Ek8V`W0STM2;G|OBKMZJUF=prcf06Mr%izB>+AQj-BA6h7jV^|RfbQ4lDNx5PtSclJr)5<xC_vd`vjIS_z7%+!jCwgaMP1I
?I(={SvVyQY(!@p6&ZmrN}nn;4iz?{GcU^y)hCb+mC@pWI8@hd!#PwYize+*F=qqF643E=sH_2<3e};im^>L)oY7z%s(Q44ggc;Kai}n7;CzJr
lQ_S6HNv5i)Ufq{1?ml=-N82lPCwuFOt^sWp~4+7b}S<h2!v9A)$-
Z97iT5yMV@aj(hS>+x{SSharxQ1mui5c2Qv@J$91Xa*#TRNbHEtV0b>m3fSLH2_h`8|V73z=d$cqMY<`X$Fu$CU14jN-xcsTLtdL<D&y#h3YFm
E8;f4Kx$J-
}l|CAoq2Fx!I%%2~^1{`pM50<|dc>#MF=}GB1U~7>M*e9$9_&8ujKEwgrwie@nZ8KkhuLHKtV*h9k*kqvogx&!Ic~oI?!0ORM3Jci*D;j@lez7
`K+pt%>HcRQ}0CffJe~~*i>IVNNQcvD2@ad}g#N_qbhQR<besAHgU#}jp-ehlRunn2k`0LkO3?_wcA7ZT#lj|)8jjOt?U!N53abIsWm|VTJ^|n
1RgL>NSpH=oG^pVWKA<gI+U_s8cLZ!W5fYIbHLV;p^!Q~5U{!lolxU8QLyHg%05P!<WJ^BQCyy93?JHIZE1ODm?y6uoVRjkNG02;HZnD_{A3I>
+12B6y}L-{fQ-8>(YKC5Dg{Pgv)s`=0ku)S(P86rTjm==JZ4-
>52Y_}4C4$SolT>$!gNd=$@<WU7=0IjDxSYmh+>mZRoHChDcPbtV>|J3~X<WG@5MIeO2ngQ_Zg5`r6{C<O&?1gam>wIsz);|@D7np<II0At{C}
#gF45M=#{HX#8K(BSqzDI`EqWDh!T8;wHb#T52K!Xh+Ljc-
8X>$PDA9?^9>F(?YyHjcadM}1f0cb+;V?AY`Kp+qZgz)%NXv~|3U4s?12>se!m+m^i!2T4I@3nyYQ?859Klj{oYr(~%&A(W0ce9j5=x;H9k>m!
%84i}TrzIAlU)F3(=*$2cNIIQcEJ9!AV4e(!73iJpls?AF${dn$$_$f>&{vf?oFJKW@CD_Jjs0a#;pfgJ)>#-
wcPle5_B%L8tL*E~%LyTJ5qh}4cHV6fdfWQ*2G7gUKeDbrulZjti_qKGpZ7a~i$mqI2))Dl^Ad?-
mY=n2N6+_)7rF3V!Yyl^F2EyRwAN{VZq|%O4_I6V<|{Mi%b@O&I%6J@A30+_zex8_!8?&KeNJgEV#MNp27e0=b$}6y07)n@tl^nebPvg$3T^J!
27A40^H)5DJ=$*qI{Rff^QMfNE(sPPL;_StMMfax9k+<c2_js5O9sg!j=CMozulSd9IuYue*5j>eWsV)VqGz4y|$i@Wr3dCnaa0}xN+lGXr*Kw
q2st-km23$cD}=ULFohLgFLVFi%)m6qYzIGyJ8R_r`Ab6!pUB2Bp;g}@~3j<PvH*OPu3d=5P|%uVnIgTN11hiVNVd`6%?HQ6aaA3HEv<car^_Q
=^D4N1E^xYU1SH5AuOM<<-
(tu3{L*`OMjM3CgFV3qOiWu7OXENAeRh+cEA%xFNVe2Jyqc5NnJ4hlpg)5BkPSCe7^Z>o%O_Z^t0n=zgv*;VRm5GrMuwS6sf0B>1(5(?Jev%fz
dT!IhIfke|CZ#|7=2A^X+o<vol?eXSPbjWv+Z?<5%1+1O;x+2zFK9g(*{poxV*9I32>|iuHDztaFJ&D!bLs-AC<w(_eek-
*WsjApSf~b9}@AXb1DeI{tZ&(f)C=XDs8N$LaP@!jW$t|2%Ho9-rhbx!1B^+~c1K1OlOO-
6{8Qj#K(M3+L1U`GJOWVr|H9PIHA4&H?&6w>K**KTn2TFL$RZs^n}6us@}~fp8dZGC|)!s6F4IZy?mn6KEV)Hz0uVoINJ{#P5J{<J9zl>u-
!>Y5NDX{)U!)T7RQZLm~n538Ta~6nnoApdkCFGCH8RJHYZ1&hg+EQfFM)mKVkG>yQ^vNAgK13U?}->E~5YLMDd+5BSS}2i2a!Hpa%Gj|ez@0-
?x|o=g!20iqU3C@2$xihw{Mf69c6M>B)uB($TMLH>@Z`wMV@-u(qk-_ZR9w11TDFVGNZY0d=K{iOlg{iOjI#ZCJ=a(psibh3H?Z~^*phS5L8x%
_-_hld$;P=y_P0_JCe(DY9Q{k||l=;SBd9aK*1X|x&nmgF7R$7t5KY|B?T^R<AE!`s{)*VCwQOWtKY4K-rq__BEW3X3sA_U-
16!+ILDnntJ{uspa^ITVzT$zi}9R1@-DJk&px-Si1zfHC~z-@-
yRnLXgq&$k;UvqQom+GO^ai^1W*k11xye8}qo_h^&ZW3c3<VCClRg8?~70?_b}kq$rLJU0AOPj4S2ga`${o;<yVuvopXyoZzP0;LBX(5b_YAP(
AJ%W^x%`%}RV{~>>hKqw)Ev41K^pt_H={;B-
|ognb#5(yBSprF?>%u)D9#ApHt|8P0Mg@5)`RH)&f3Q+h*=oKRTvuBSU{sGuo+&meF3IB{U*gu$N9PDC-
6#fa)#RysMi){v#)uY;6SodSSgItkAMaW(Y3s*pgri2p+1aiNEa=$ib*!x}q>mFyi`vs0etL_(+4|l%=GU$B|nfp~=;_g>n;0KUHl{pH`pJJo+
r*H?5KUEAKRi5?7b?JF$gCnd<&%3~T{do&)^DnqPqc1)0VE%}KKXU!~q(QLMrR3*3n@eK-dDD0yb?JFWdqZSLu0Ov%ZI5Y7&$}2XN$YT=m{@v#
ue&*8U46cSc_pu`Kd;ZiIJ#S%bg|ooy~?uw{O$^M>3Oh`wBK#%c{Tm?r+QGmr}<-
Ae||snSbAQ<y#9PTVTAqTw)DIqAYp3KiIB?=t??IP`)9L$0Br8~X3gNJfVp29zXIe>?a>Vyn7g)z|HHUzM~|}Iio3QO?5^z%*j+m>^rs%I5A~{
CA$!Z}5#A%#T`TFq&*V^rS`N|K$2nAc_Amm05FC07D6cdxf<Q2%z`M&NE`{=M$MFSS?JkRXxL?UM|8}NymsM0i^heDOi^1G4K~lQQvfNv?Ds%T
s_Ll8M);Wy(C7miT9sA<t0&>6RyI{<iF{Z!E=KH`*&pzMGF7x4EbkRlf_q=)Y6uu|Bx!J(K#lJY3ySpp8yZOf2wF}m+_2oBnez(f!xW%hDL?HU
R&Cfo|GgKk7<Cvif7kV#T(D;Ai{EGy?qQa41wUhHXc2)`g<XBr<^RrbPoX;jto;>ds%K<xg?!3Ui=D+wKllR3QY^!*7XVuOsF{yq1<n>Pcs<*1
%Qu(o1+p%Yr^u;`NegZ3>A5bOJpRe$%j&XXg;8(<A!;>f5id&pO&CdMwog5Xt@pzn@h!uP5$BY>^@plXCl#rXN_Wyp>Dkk`SZ1?Wy`Sa(aV)yy
oM(o^KaZcl}s^eQS{R&q;Kj7TX`_G?O_&h%n{4Y5dW49eTe--ER|8W6+#CZWHI_K}aUnIYS;~(yq{J27QIAG^W0l}}6_&H<U;so{Q&#$)dR|_;
M;9Cm6j;l{1!T*%})i$L0s~0WeKTL4B0<Cu7N?doH_<<mA7D}9qG%7wSZmJR`TA%1{QE?Ye9^+JFimQa;RD2;W?sz_mJH%Cj9+m_Gfj}UCii(^
3seIwO>%>oReDbHrp9;g}kv~<M`bG~gDsIXn)mCZ|RAZ>P3nh<a&k(2rP;pZpskV~6LB&n}6kQV;_$B;=D1_ps_;5~dCm8?)0)ar*92GbDQ&c6
$z$br-{HY@Fr{d&Kk(yF*lRZOKf*!D8D&33Z4~oCM8BXsO%aC<r_#6kC!No1}j>wSC2Nrh~|9{zX)(ou@Rmo)XXRdtb^jVt=-
yx4xVi~e3cx_dd6$9p_3eMNEhDl$bLjOQCx;VH6#*s}mt}H_q2e&}63J_*x`9y*hE65z9;x3##Qf(!W@l5_yX<k#DmIn&w6C!u+R~*LI+%Kd%1
uSlZy9SC6d%Ir@>3-
Ss=;?kr#D~G|7el&VJZl*Di)F?A0{T;NY!iyxi#zV`elc>t2m}IwK>idJANf<{Pleb0f?Qtay<f26Huio&{3&d2nUDKr%cEcKm(`#0alah$19i
WYtRdVZr2FOQ-ud3KQT2ZL`%~85ueg8mM)wQgPLcaX_6%i>>={B)z-aye!?&3Z{(;mm-{^CEbmoj7-
<n5E^f}J5Jov{UYk@_dne*VEcox%lFn?h7Os3Iie|;-3^M@2V$4_6%Bh^-
FfkkXQ=X>n4C6AeRzGt5=vX<S>_feTYDt~n5k5`q*LiESC_Khz3GaB>9jUR~lqpv3qG=DN)f4-z27Bn9-|HT*LDiIGhKQ#He2oTz-U-
>tGH1njG%pWf#vupl1qD0J}G{2}izo>tz=!-AJ*F^nOC6BCE0JHhyU&AcskDoskfcay}BgC9B`crjC^Jfam{E4$EIP)i-
1@kAKHS;9t#P{~69MX?xZ2maZK5z5Kai$EvX=MJ8JyVcsO!f?c?3s|&FnAKZy}kU2cmc!j<@`8`-+KX^HHD9fW|--
5Bp+5nI{E;`?Moj`m7tf$5%LRb^cm@X`MXoWMxU|nRJPr(Ub8}A-7i4&x!2GAVp(&)T=?-
UrtcGdww`JyGWwjHB5wk?fPP+V?icw}p|S>h9hz`{i@P_-
+>pIN{#3}cBe&yil(uz&;zfC?5;We1KnM<DuxAJa0I=hk3wQi;sH|?Yf8jfIu>kdi`lkp*<gOLh`~?}0jpwlV0x+<8bA3|srwC-vlxqDWdxk)j
Ii&VX&a+m0qDtd!2w@g1$|E6P#Z7mXY$8&YlJcjh^Nx_?7G28g+mJs+@nHgiKp>ETU$R*%R)2~>C|(0U&;FF0tlbNKwNq~|Zo;`r^x+#$iXE>A
;TwxvPObOLzOfK4pt8eHg_|xPr+5*egzXt*d+)XU_PZt!KbH@R3xQ^bKrO1kE;--
v;a+re?9Kl*<<MWlmrrJo078K{FH}Ty_mK8XPRHBylAsXC`U~iq0-jGw&n^P_Q}jNmaQjm^^ma)Q$s#9&2{``(YcElJm_R5Ue~O-
61Zq(sHu=b(vKutL@M{Wu{sQ)Z;QO-
(h2_l?3dx?Kn@gZ7L3blhPn2Su&PpJAhVC9+6BQq!fT~2%u0K!yR6(P+(3>w+i2}YG1vcI$bn#)Ta^z1@l^_rZgwnL3$ap4Dl_)j5<A{Clj2io
piR{~#G2h`-BO@d3*W_?2&VK-rwT6blh6azk%@Hv1Iowb1PMRMP5ZUp{5RzY3RyJqO{<1R3|HB{tFrjP${}{9Ef%Nz4hk~7g-
>UrmhcSN`v#o5x4SyJ$=5G{VZ8Y)K56<UUDbn9I!If`3AE(a|`I$3eg5&pA+#vAI9DYmYfNI|jgO`B#+AY4}hD`W_0zS<_%f8_6+Xt-fH+)Cn5
0d`}0RIvRPHu2HL4z5WXa{h90|aBnh#wdi0#aZCfj}S-2m}IwKp+qZ1OkCTAP@)y0)apv5C{YUfj}S-
2m}IwKp+qZ1VX9f?YG}nKVaYAAU1Ds=iec|x+DGlW7X9sln-azE55on{XI561OkCTAP@)y0)apv5C{YUfj|f+DE>?!5C{YUfj}S-
2m}IwK(OJdr_6tMb(#Nu^wH7r2?PRxKp+qZ1OkCTAP@)y0)apv5C{YUfj}s5VCOe9NPYvD|3fj=qWXuf^D#!79|D0uAP@)y0)apv5C{YUfj}S-
2m}HFgQu97OKP1^n#Q9{%q2}vD8=##1OkCTAP@)y0)db{3{nvg2!t%j$skTp-aGi-K+`7>2nC9_-+r67cldk<PUrT_U;~t2{oeNuHbme1-
V?a=G4n4-uLy)fwNIi^-ro5Kn4c2#6qwFZ4Xi5)_rao3k$x0$wL-
5311lc_f%F8!);@sxAlo}s9|k$Kp`nYVfM?)oGsXod1w4V4eiV8IQhTHZ1yeqxR|L`%@DZ{x4i17X0<I5TyuCvW6h%%rpTSzZNM6VfgY#JzB7N
x!3P1%2TRx;$grd@uLA5>)g6SHd)_~F;f$e=z=mWPmx<Du3i7KzM;0HlYAovW)mnZ1zf+-
5mbpy{o{|_r5Z24fzAANsGuLxNXpFxbfpgw?sbSB#i%pQ<*ru=}~`yf|_E=3;z&v+Sk)?TFp5QtImVS+U%E?0!Y8$kI-mk+l5(f2nay&@F1o**
7~f~K-T_JgTD4?^<Np!76}C-
xwu{mR5)E{RC6L47q>m&lUO3CwchFA#zA2W4TZ<>Q}!Z26$eAA5h%^#@%)3B|1^dK&;e@f7P{ug}cCxiGb@G&BI7*ore^XusZ<ptMH)Pu~_P<-
x#bA>d>3k1Zc``D5=dy8e(}g-1|WIP^q)0D~-a*<jN3*|)hU^mKdiYmb^Uq95RS&6eiw+u#eGk1Zc``D5=dy8h%uuUM(c6+XI`{s5T6Dh<-
*F_<>!)m!ZMIJML_&jSY4SgHQFX5I%V?aTOl_iSHAXM_P<5?k|C8*sG1`GZ+1A8h%f?=QCgpz9~P{-fJhDD^6n-
U5cvlR@oP0NnjS?e@z1<@@+zruyLhMAEEtLw)l)K&6|T3-fF*PVLL>n$^sk;c*F3d-
L^d@SRxx;9!G8ei{Z{Miyf8Gw8}6%u4xS%O8DzvGoUCKhgCc-
M-N6H#5D$(9=wWo<N6W;L3B*@qP{ZK8+0Z!Rv{n#xl*V%l!dqr+XhTXsylOE`uc&;u{ljZ0_;|QO5=!?Q}~&8hy}_&l;SjXz-oR{HS~SQK<ZQ2
oSb>u;q`wzu5YNuAkWYKMK7<45`BD154X@gBU#-1m$PY;d%#stxu-*FEAeqRE-5%?-v^cJ&k;yNDhxjuLmT$y;z+EqsstJ-
t`1rWZd|UBN64GWXE!7=wc5B%#RL^`g*Z^Z26<_FSh=m>nFDUquUp{{i5~35WNCLu&{c<9In^LTx~G*w>EeeKjwbft!GaQdeHIls68M@UH`S3;
A}wHPvDxo%L%v>)aA<WvQK>&jIyzA6HdiY<t*^KQ2as9>m7ahAj==GhsgSat)H3c6{dZm+b>?P2K8urgC21o^i5sOyPlsxU+d6vy@L?z)5ii;=
uYtm=L4LqXAhG&-EZOefMla=FD}l4tIOcgyc}DA7<K5;-
n)bzSovdJZ+zF4+2D7%^PTeJSw7Y}gf1Us`DdbssQQDgpXmCJZC~j2i`Iv<TAA;wNBmRwHq|TjQbenD=wl%|sJWM-
J3lSlpBO>wgIjK#V+x+l#i7Aq`BBg2E`}nSr^9#p@UI*tADbU{<HTU1<gh%k_curShN%D8_JwZ0Xnip8jS(y_bI&P1EK7RQ;98yzw~M(yARQhs
gMj)oiuyU|`M9=s1N$UzJAp^#bgZHx*3#waNH>@oya*-x^B>HdkIavs{8$ADTRs_-KkEMC^$=M<vGpI_zB1D*ls*g&y7HaeUkB^W!-
8|M4&5w7%fJfzDF*HO;9Vcg`oIA7C-e61*zs#`FZv05tG}g&`qX}#OX42tbq@Lh`C3qUFd7{T;CDT!WeA%efB7*B5Vm~K<&V6-
ndl*^eq!rCx_x2WFIpcQ)yhM$T-
4A_5#6mrM+?!LZa)C84}kh<Ztwo}Q?Ji}<V`04RDV+gfHX&AgY*jZIs|>i{P?jD{*~HD5ZB1IiO;SaR7Z_OyFmHT=I5iY7t6<%Kl1)!>kqnqW~
Oh5_JwV~cztkDD;LG`P(w#Wbc?0A#MJ!gmIDUC_jeTS9Z=u2_6tegZ~`<R)V%ZtHaO@LYcUDXpt63(SO{OqP)7VN1Rr(1gXr=J{C;8UPX_f9SO
2l?3*CM*(FfMRJoskC@{>=CA`be>vnJ3PmA{{{YBgDr^#@!3fywJ97#svVO|?g!p+^Cpp$3rr$ocSU_PfmQ6I9ph&{I+0C#VTT27Fk4G(Pxx8x
Zo7?u|i~KmPtA^%Jj$sQRCYzM<MLRv*xM!hm{f&<Du%YWgq;E`RNIf$NXj-of=pX}_5I53ZitEe1Ciy@sOr@aC>%r~zcnjE0ZRPXmG<ba|rhFJ
3=U^%GtHvF!`pe$o2iZ7kVLCV%VAWRk(;IW5qGkgGMClo_;laD8Ct`j2ie@anHLfCd!50g)XgLj})AmJhQ01FsLr`iZUo*!G2Pzes&JeY)oI)2
EZk)2C0LI<3I@cQSeEbWP1^$(M8={^{hCl3!DE>U8onfPeZ)K|Wn`y6&#K>I9s5Z|msl5(m_rzN_&P0XKfXz{to*e}7j}=IAa?KH<-
Qp#N>2@0!y|&OdSDggakZ*=pauci!RUqVT=aS4K7n`o4rHm?Xc{h=3QLli%65Z(l;W52x+?xpOW2cO*Y4_?4A!{^1W3CRAzs%F4>q+$mH3ZV*c
^m%Z~&S=l^|zpZk@m_Ljpb$+t4a_-
#cRy?Qiuj~@*HD77u^Yo4UF1fyIgPGs;&O6;|ekNG*^BhnAx##ApC+L#Li%fNQE7yC2fbn|8HKzZ5N0cWo&@_MW5}jXX!s*kJxo@BR#rda|^e-
`_U#F!jHWa4D7x(u`D4(~%)4vq8`3A|qq0R~W)C0sF<IOU$YE}KJ8@?lO!zvYZrj32-5rW^)kVvemufIgWDkrGdDr!VGYe=mUCusEGuhRM5-
8}hK330%fF{}8`D)$rc-wkY)B+DGF@&_kzDkF>@k297^Bp4eHJ|ZDL;&H$M(pgEw<DAZL$qP({rQeO^3&8lvr1F~|5C>gw^2zQbrtqh}Zz|79A
|bEYKmDmPFAAH*fp@H1xnJGjTM*|rH_i|8zmgG!A7{WDe2=7JDnnem!`+68;hugv>23gBJ%M~TQz}JLkPr2FT;Cjzkce)E)01unYQLIZ#V?A(^
#oI$yNr4T!IP?50h`#=_jN0B1-ss<YNP5F;xHauntG#$q@U2Z2@qf0Tlu^IHQ#vp*^&SYN*tPfBcH+bgkM58P=4-
V_asOJ@`#xk9HTye!Ge`wxO>d`yI}2C<;P`{0qB(?SaG;ujelP}j-boJNo-S_!BkLt*CYa_Ckds1;)z58Qm9iCLfjDM22ZscF6qz6(pQT#aTn|
qnw%u+!Ggk%;TcN-
<U|!9upEjbQuXyD1o@I5AwVgpoXksLl|=p3jXSIx%a;u}36q}$n*#OMnBwbHRpCmt7w&&)zE>QS9l`0A#!@%zP9zm`FP@0QZd^Ar$WIcWKZ+|0
Rp@)v<Pm(;e}^7$&plGk#ec9vRbOKM*O)P5u!npd<5KOqbk~7uOzOPoo6B_h8Tb2f<L3HEN;goj9G}u>IJ}(;ll+_+U<2;W#R2Yolj8trk>iy-
^)Vqp@u^x+D49%p*bi*V1*OGkg3`If{S1nIWo}`ep8lXb3)~;+)=bKTn&)lu^T%F%#X`}pv8U(0o*u8%&5@-
g_X)UMGFPi^{o#@V3Rc3z|El)mo~4Ae$)JLgP!))fS0v%LOR?#Jk=8`Io`UoW$5;M$1FxW4Ii`vMlOM0}FR*Qi#8g;o?~ZHI0J3K$q{|5Olvnx
Ch;LF}WQ8P;M^y)q`+JvC6~IPuJ;Q{G!~s&Q5^-c*?uP1{dXjs(x&1={=zNBMx*!5HFMV@)#qd8MZqyS0_C7w2(H`Bv>W0(187=^%Ml!eY%N-
ABk5iTABCHLVUd45z3D%u8KBK!_fjC$<PvY>CVfCRKdIRdUy9PZ$y$Izbx{>8`53*B&kUasKsnoawAOomO_D10DmC6U{m5~p!uj1MP-Js@GCN6
fH+U&<e^#LBgGUzAhh^b19Nr^y1_;Hg!Kn{p^YpoY#FWIggWZ}luXb@D?87`!cs&I)!3N0r0kPu`U)fi?s-
2akKE~vXBhms)p<Bfcnd#85*gX&zF_?W^U*T4Yxcs*)?dqRpfKXodQtDOL5Fm<aQA%pd=8I^53P=Da!a91W(Gojf_aVTFkSW{5CswWV>+V$0qa
MuV~l&R`!b!b-?rg<e2V7*ct41~3$^ONvn5-5F0zzvl2<2Md*sK)Ca46y%Q4TE<xV8AGm&_Z5_OXa`n-
v^>6)4?dv_=gc=G$#(u4m|vm$zcgKFDO0fCi%%1l%VW9+yTJ&2Gbl2oX3_ClE^b8VR{nRB^PkT8H^TU-Q8d<l-
jeBf2@2TNUvnEr{vI?czi129Iz1Ch*=z-
0VS^U<M)8`1FjZAuo5Xu@)}5f@?`<3H+d>Te(HdaYlF#+5iEupW+dw6E|{RijRq5dFYJ@4+TcLQ_~C@o^(#7!A(xQUV@7dsfp+%_xtaj+?-
WLbP`4)`Nl#4}i+?=mMy2K98Kj)t1JV<e{G_W6zhfZ%(R$vyDFhVmFi|>wvTN5aMSy^&75}vhXF$ih>p<gsr<yBf62^x^9UT}4dk^|l6FCMBe!
6%!Z~HJkK}EOK(a#Ck{60BbLyY#5CJ?f#Edi0ARJsfkIO`{oxaS@yKf&&agJa6-
cn{K_yx{R}Rf0YPqIZdUf6+xqkEokn1TvVkC%R@}LFI(E_qqhY$D67s$rMDR;;vB=Tc%(=)UH<yK;&fK6OAzK*$$sA)~$6JjE9wHT<HPeX98UJ
$cUlcqhitgc7ewHrBoveIz~|UqM$Bq%JiTl<Q83G_PbK{^QMCIM3OIpSrb$B`wG&Zsp*c^I7WULtCH>!*xZ;hWr}D3Nq>7u_DxNJ>j`?INm3g<
+zkszCA$?l>FrJ?lR!n0ZpH*qiB8pKlO~?Tgwqrw;w~^*u{p4Vj_cvXd%9^%a{(a99><8ksFB^$T&k<nn*VRrf$%>b>l#g9#(2?>x2fa*w>ip5
w;?k|e$vio>470r44S3!-
NPGIRaN`|ZMN99ZAmeu!jZ2~#AxX$PwH~zI)6d&j+E6dE~NEpo0m8wRr?<rk5WxIwh|^MOtWTEPlEJnd|FOG^7D+enBdX66w=m6skRkVuu@pPO
6eY63C%&h2=2jX{AL8bySoB8f0KI|fD=ePP{P%`TF(Q~RXdnBf_eTnO+pu-IAo0S)Py#y8aNvviL*|o>K)PXcoldAqLPo^Zh!M?sxbHx=@^8+|
HTC{p5`;Cp5W-ph=3;{a`lYvymaG6M=A7rXpwfKIu+yEQ>-4MKdEkQ02UccIk$hhgrER#uGEvqABV0sHPsXjF`Q$Yp9&$Chv{a@=w48-
cT$U;0M|oHI8GGU=Al>GOzlJh^psB~SbAX|NPAa(wFJx^REG~tjWZ~pDXX4zBbvJWuLuez0EE#W1V3f0n)N^fNMn=!<N?+3nV4uxHDYj%_Gkwl
p+;ljJ?}|FECEW7LyaqyuRX6}C+Jp^Pe6SPv66;54<B^Ectg&UF!`A<UKuhCm8<lF0}=n}#)fa<=83_bg2{;%P$oGk2*lY;sG^8)ay)?>9++To
e$r*R4j)qqnH$7m>e4m|X!g66;fLVC*s7-qULx$7w0qJ0B=GjWZ|YR3KTjr+Y66@6lIGua7lZ1FJOHK-DRo*pSWajdVL@SL0=NL87;l>t&-
Vmk#YCwl|A^Cv#6JSnA(=3%ioZN`<DwzzTzRORB)fH~1=|DTWq&uqe2~GYZd@EIqrPR3zCH8I2y!+Hmy<*{X2dt4xb+84ojQJe9PS>yPm_}bG=
QS4Et+`uySssUqBt&b*zD*PhGy6eZMJ%NBki4d#DB(*A3s&-38HO@5(Uf8GwF<>{T-
Nl$1gxypa^+D(uLPW+C$J_SbiSxtQL|2Jz%Of>Ga*O=dIc~)%|W*<9bqA6y_h}z{<Qr{XGvnL}$FR;7=UB`U7viamM0s;|FJ;JY#lvKv$4ZCYX
V5auONMxeFcqsVDWxH_FP&aQy0O%sh!|1pjf3U+owBQJ1579LCpH(-
IogS=PznJzzJfb~P!DUGU4s1I&|oYF8_OuNWKilohPYK(}Cg+#p5%%a3V<B&Uy`02-
e>UQE+a_z(daFW$W~Rq|nKB8N6%`QyQSE<bnO^^5{=^}I&`!ySO3i?>?bgW)p_pO7^m=0n8|f(3hysz<#0-
H0<J1i$nDZ}014<GQXp@66+HB3k0`LzZco6g4u#u3?Q83#1~+_Bg`UO|k5{2o^!H4!~Hp8`ZHb!I5OssvE}<Tfi((6xn~A+N>(38xSzzOtJ>HN
Lh0k)iK5TgQi>owi6r6Y_dtbU?PaF-6)dxe!VyM&AfT{oZ&ojKF;rP?r_N8x%b?!^Ul5R-
aDpg_)eHWzdq{s1&BuCLA2iG4>SLr`12yhF#C8rJ7@SHau7Z-
e0&Og=&k3>JcrA`6pnxVICUaIh0RaE`SW5aUT1%h{Rv+GJmoprR~7Y%Np=4GR8d!v^s$2J>hF{~f1W!hgHzK_O8=_BUP*rOJk8*YHYZL|H=PPD
9eJ{G!8xRpB_DlruVH2;=#+~R=g&{c?JPx}#$+jTD*F1=W}G<*&@|-
y`QVI&oj)Id(DUaj0NeTVg!=P;+&PdvQ1?gk$F2fC{Zb2i`=`MV%bt_F#l)d$PeSv`b($7KFyP>~zq4~neC;W8EW+dt2b_JF=|tL-Ra+kdq4tJ
fGuXDT?GLvnF!L}qhCB0zrJ3HN1T;S%@!U?$IDma4hB@hEh!fv~y_rz{6zYtN<HyOK5E>QAqClV552~l*d!Y8AU!8!q2en*iiaAe0=^yn^N#o!
kvyJgjraCe9WQyDq0s&)w`r(JPx^pckbAsTf#o(pWLB@`I@HoRT28GNCfe@Yf8529SFpHl9&55Jug^SPY5GQ2qDdLwre`73oY!q@{NAT#V<ar%
a!R}1Rc^$!+L>BcVwKf7FVDQz?p#G0Lvjp~+`e7&Z`O%5YLnl=vfl!0cbG_gRYkkre>V$f<O~jcK+~f>_K&U4B(_hZ<?I;6*VsD-yb3!0Aiv1b
GnG^8$d3r-B<m~NcGCu@DJtAQJ^BC;g_k1Fy`Evbp0YcXO2d{q)0hW)%)D-
g3`3uO!z%N8vy&>zLgF)+`3G40u;1&n6&Y3Zsxgu|dKp>RBAlm&&Q=t(Ego<DWX-
_(7EgpeDsMPq2ihw{MtQY#J2nYlMfj}UT`$HfQ2m}IwKp+qZgtbKQ`Ol>hay~{y_@&R&D9NYuGzf&o0(gDUcd9f4-=R7r5C{YUfk1u+fj}S-
2n0e2Op^Kp0)apv5C{YUfj}S-2vMWEJ8FJ66*7T9C<6iKKbHn}{j*qjD9?X}pHL>we@3lWl;=Og=ZUAV-@SqTrc-hLGiH4?o&OvLI{%qKAP@+I
ApeIzAP@)y0-+8-`&9`90)aqq@!^Lb{+ho&JTrUdpZV)d$#>1u{4-
YmtjRC>e@910k(|rF>87r&Teo)2=l}os<9YrY=gyteum7w0ef@oXef?Yc|2s8*YN~r`O7qX2J^L?b&+*sUb9w%};;Z-
{e_Vba=RbD_^SAc(&(F`l|F2i&`5hgttsVLJo142Of7a#q&A-
q28%yw;IltN9Z|%C_hM)cHH!lBAIlrl^t4s6myYIQ@{%7}dU%Kx;&42lUS;7C=KYqgHcXmv^{YaC+f6nAT@WA~yy!`Sf{{HVDaQU-
MO_P(89-j+z-<Riq@qzna-ud!P4?Ljwot)S7cI@r9dkV{6m(Q;`|K*oodf<V4eI6Yf8#{XBNMXCs{1;w$p{whDm%s6<jZLpg^zhH`zWeT5?`po
=F1xwF3-
>?p7XRP7lHb`m!{L1LlODgD<2s#An)BJEzxpf5@9+Otj+X>}``h1s{ITTscS?T0;y*Vv)zmc9)Fk=59Xxk@s$XEoCx0v31^@q)<WKqe&rK;jcU
;o@(^JPizIx~UtzBD>A8(TUrsFO?{`h10l9>1Ye4MxY&;QZq_wR3dMWAWF#_|2RocQ6t`0+=d|GeZ6Ddhi=+aCzd|9ydd3cnA*nE1K*qWDq2TY
iwJTEn=wP=?UL!fKLSSgek$AA!+&^JN9hAKh*V1OkCTs7I{M0a~mI58=oWs>g^ih~&>iLM>B(K;|n-
9U?P7=*%rriy$;O79;Lss}o;Xmna*~Cf5#T$ekfnQ|DZ);qJRgriakz{txwmbu_Ov?z@ruL#Xc_Y4?9tH=e9Fcd$my3ex<L6<TAw@y0m>`=4fz
ZF=Fw))$YUT1yV4{)+-
pHr_29i1J}mxbrNwVE9LbLhqnV?mIjFeFs9~rB?<A2Va5PqHBy0g5H!s8m^FBeFvwH$<V>rkui+j88bqt#2AiFsLPw`>UF8_@#I3}0&9sq<i`*
Q1Oj1=Va$_&R>YJwud*Ju>-
usLR$UrZJRi1a4|PKV(=!%?Ivmg9?;ESIS9>Dn=P?s8pHLq@7Cqaqy*le9cZRUWXy|1XXd~HM*TvCWX7&d6Q1d2KRY#@$O*LtN)LRP4AEc5alz
oS=wzf5#M<7%IQgHjzOQl6vZF94`sI*bC-0@cpc2KzaArPt%H22&%_PEOJD^35b8WHZlkgm;(tueR^?Y{`uM=YnR_5BwNv;U$OyZ=JY6*-
t17{ilk|3y_J>UDb9`0IEU0h=|NJ0monJzD1h6HQ|_&e(NuEgzQA@QVx(p`!MQ3=n}psFtyD?cF&BBj%I)Q+q!CI`36%gvZ*Iu}%#*KST}_fk5
64fv}c75uy6*PeWR;avdNVe$`S>sHujD9)B%TnbQc2Ktlm4LIU0ZmBT0Zha9Gc8ei7L7`7p9GlOJ$2-NQg>j-
jx>b*zT`S)$nnMbv3e8~I|BFD?#Z!dxPN07GS$PuJ%IfC?_7O>vdB693|johyaFVSAfPnYipR>@Q`S)cj``hH(qV;UN<)v^ObML-
~PVjJU8wL~`pqcR{=Pk)O(?FE|uA?rgR)XI3YF6|X|{%59wEFYgt5FxrTP(92&(ViEuQ6pQjZixQ;)fbO|*%6<=TKGK6HfR#(imLNhfhUX}!JW
T)#65o%IJS}n2|rDBfyXP)UybfS%3iGTJ+puR{xb+ou;;JJ(7_Cp#xVOYjPqB44iKHcN<gExKE^Keh>buX)Qr8VI|BsqQB3y-<KEK@5CJnvK-
}<q(J>LK1%r_b5ULt9?^!M5spu1^Gkc74X~+R05Z2eTe5KknqQiXXHeF@>3f`rA*DYlNfe?+os^0-yuT$rBhxUJv-~PU~vpF*n^9cmPx*~-
#K)p1YA`r?4*8iaaTkU}6pX&mP*Z~+lUuzTxsM^0dn=DX$fEMaD2BbMjA^9`}t7kOw{x2KWVgFaJt#}Ide}(cFs%-
xkcW27j|CK@*pfUWQcMMM+LpVRQ|EnJTB{~bI7QLS`M^mXiGyo$I2n_CfRe<kdPsIE}7ZYK6$o@1WXpcvkeY%3>wpg{3!+Z8n!)RdJ5HY{3enj
?)KqD{0dV$VjuXu@8@f=+A4iK3i0-
=(A<3dIF)nb6iJP>N6<JIkm4dwIInS&VdPA+nP2n0gK?22np$gV)qrqS2m*QZ`T{b~Mp<JIOvpOxS5rx*PHgAYC^`dgkZKCj5Xz4zXa`TH}^xc
qbH-
Z<yIigg!!uFo?=LzjkzBtNq&lgYfnU%N8r`U3fVKYfPthy46SgRi*nzyE$;|9kJf`D3k)P)PF6Wis78J&S_hpXa|XaPNC>rq1_$+vER4#lOV)J
qv~W58r>j|6tGOdJnF=`%LVbYku+*Q3jeH>**<u|M~at?fb=%_xrxPa_<L!c+DT0{H30y0)8K-
AM8IkaD30fXTID2Z65tk`c`y)&vh>?W%7JgKKJ$=?7O$;b3OlM<>1P_*L-`g!4E1=9(UitAHSJ;^T%)Y9b9>3aBz0-N}hk&$G;@N<3F-
^gzNuz{eQP_@8~S&i}HL;z^Gplx1hh+e~`V({(yb1_iq>fcJa?<M`!o`;0HhG>)R*LFDaLFozBV+qi?+WgFm_9>>GdG_WeuOz5gQr3+K<yO8%^
(%qqUD{MMoDtAD`b&wfQ*FYx$hIe$oFMe>IX{!lBM$^8ZUNA?#yym^e%XJ-
X*$b>Kc*00QbMa7=|Xmqw!@crx|fBZwOUzqvAR&~ve4$0_4_+|=2qeFq{SLKyd_)o?a2w7H__U-%lw%g>-
7eD^uZR0X@|Kk6VWRBZhd{JK|Ah@fyV6zQnuVWZ;52wd?2&VUVA(##p=#f`kzXR$1-
>mc)Jj4Dtd$4qX0OOgB@mCz8Qjg_x34xdnqtIXFKwUk!0_|ahiXmbHHyd62Ek+2Uw|F6t?(hpJ&|<{j0;dB7Oi~LxvyQ%6VD#WmA!W~?Dz#WX2
MRbk2P_i(TQKVQ1zKvlyEm3cg9B<)P*%3iES#Q|^emiiz60o4meB7&x}z1!!s!lN9rF{2?szEx1Q^e(!(R!AN?9*%U>>qYb8sTjU*$kuS!jVex
F&}}k9Q#jYS};8kMvLWWA(w&V>n|ah9eG~?nt_Wp@Rh+O>|%ajxT-(PLILWVOk&ti{GRJ1kCY~1FNbSMj?iyqxE-iw>>k3dOt6d07A+LLG%>6B
116Ud<W1|#yg09MJtqo#tzP~Kh6}4ennp(g%~dWE557p@uT%em5)D#6!kqq{_YE=$Mk&|OgG;F^qBDuqUW6&VC>)w`{Rtk=#JrMp&V5J-
9P@SeEewrQRU-LAy&)1rpBj#X!eRgAXI4jr<Uyr`9I|UkpDxdxJdzGlWY{5;Pg#=?7j&q;1YoXn>29~Okk5%=L$?fkz()+`{UdMqr3AbAcf330
D$hF|EYZZX#G*;<4<7|b<|R$qp01P{Z*9NW+MdAn|V`ih6*S;SfE)Gn_&XYzWAG=v4b<L=<WldW-PrKR`v|4QggxcFHrn3&+Ujp|7MK-
{uG*P+eXy%crDuOIv9aL=?o9fg6TqF5PDR)O9ToG$}6GYfpkYJGzh0VaCOX2AiCqF01z<O{|v&a$}v&^#GhaP6NUaN2kIJx7AT?y(5TY&Ke)a=
8?8Yp$Nh=SC+jjo5WUL_fppQ>fC61c{9SN5P{1U0!87Z2$SxQ?_)|#PGpI^kmd}9#`Ss6H=--
7=$1l*u2z57_!q5Nc^?S2mdcHw}=?u62FpgV)=>N@1N3TCL-AWW4v_3Gu{|mTW5v7nh{}YA&DhKLva0LpgfmY)p)FaB6|Jjb4|0$j+u*}dL!p;
9|*9t{7|AUyH5tQxv0?z*&lCMLs__zD6%Fi#M^>5bNACi^EFeyYc|Fh4#kOJfYRSc+=r7^iE74`g`;hw+8ppVnbeE!a$0*aJ^XV_GxjK|Ty=i}
}QapdE41`~+Mm}9W`(fXJ5{Jjh>9gM@?g%qfw>7S}ZRBGL0gdqAoUdY(W$_j*@e`hOJ`aQ-wkna5kr8AiR_xQ@?9$47~e+nskMEq<u0#WFXDj&
bVJ&aIO7AQ(*3AO(#7V-YC1aALV-
l+l65k6vB`@dp_p9LuU1XE9tK=J#ZzeltG3#EUG<)43n_kRJk7uaE3NQax@1RBelRF6`Q5rXLG`RA|mE6V-
vjG^YA89c*^{&jstGyh!bla&q>_`1#ki){Xx!HX0<|4i;oMAJV}D%FFDKPgu~B;oWV>y{yyZoUKPNq%Qc!UU39oo<+bBK5#CEa+{<ClI|`Um%6
rcxHQ~ThIfccl$0-{LDKcG79}w4%C%|7AR2ryvv$`JKWp6i{S(a6+<`9{}GKLO8<v3R!#m-H$20F-
iC2E{B(don^#@kk@!Ez_|f{K%EvDNs)0?$MW{y%8X<^2$XLYdpSR%FKl^_J(OHD+pMyV@Ec-3;wFMS`_-
Bhi6#5Tp?YGEELltN=>z|X}g%qH<ne|bsjQ#J(=kE@D!~9x2e`oLv3wj%7yLrrT2S5t771e~bs!#%LhPxVt{(b?55dhV|L&im@5fg`+*=v@q6S
e;EM8xY4_u|$cp3n*b*B?6Y3=4Xj@d-pfp)Zg^Z9KCMf9-{+)a=FWrT~aP|AZk5{Z$Us)eJ3Ap!Ndy8y5(-dl$nAG?X_}MQTO={Hx05e-
Ji$E%sla;%BQ7sKw`BUotKRZ$S>OK|6F9^}3;q@mH$4)<37bg)vc#ztHQSQ^v9+)PM>=Px&t3`saK;DzAT8>z`A&CHE*adlyn5I!9wIT#c&w{x
4L`Zj+4y^|+G3A6U9XpujdG{%vqNP(YDl@C*xjoAC)r2MDwocK`rA{PXJLN9&I&AHP72KJuoo{#ti5SDQLfD%6Ihqi(2e_^hJt@NM|)A{~OVQ>
ax`q4}w@@Bgax`JZ?r&Hu!iI>DlL=YOI+e<Oz7P;rfSF`NL|xAk;pqC9_9tgfi#^H<#!BDHz`YLdCD&*}VCG7oD4)MBc*Y@Km9JuW?zIGk?21L
$$%9YlAuLU9;93D2-
U&Nz(jcwQVpAYWZc2;G1FYUSfc>yIiQe+qHxsANPdu>Nqxxoo2sJSn+sakmSee>qmVPhbT=XE6QC`u?5ZPa$QGh@Y)SpdrrxX+-
QNr;I=#5C{Z9jgNI2>ifUq(6M`d1Yg_pKMbDXwVD4x#9!9@Pn7!8{7+4e*P=xdM@DZKjzxU_55t}R6VnPMp;=90)Ik)hqPx$JKnj^5fbM_(Rr&
bQ`X_PC&P*X$qrG=F`UI-*`@bSX^y_~_qpRihKd!;5&GkR|=kK++{s)cPU;k6nqp3APL#=-
<OP#1xLa%?WGX2dIK#1WFbglyrsK!D2zryIq{a@xMBptY+E6V*}$oSFvqsqrGKu4aE1H@?myG?-
hzuN>5x4pX9{~q;T^Tslsbp8)~LL`d$ALMk-
Dg<ir{2%oB^Yw84&um?o6tMkApMS_AKK~H8{|h{&P}cc}<|iZ_xc>`rK4JLh)yI$4zpVXVV0sy-y7Lcdwy5IcuM-iU|GXDB{yL!*ifa6YI{%q@
=a&M<Uwh?iFKm3|KYtYzKl1!%r2a9j{a#sV43k3bp8q^sT?Q!f>7V_`6mG}x>H9D2+5<)C`!6sl(Dz>uX#R)hf2w-^hra)-
20gwk?uLO{j9UBOe~MUrTh{t#)c1#~FLhUsgQEEUQ*(qJh5jlBsP8{z^!=wbHenR$0FS=^-
IiJU{`d9se+c#NFQtqScteVLx1*JnmGJX_QeONz1#vphWy|d@k-y=sgf`UtLKQ8r!otq~F>j+F{rz{{6r^nO%Y{-
90md^cUI|$I{{3GmSlvdce@bhgkd?+TDS(>XKH~xby<9r#)zyvo_zUAO9W+7^{h$|u>0p6_M*IiibfADqI*8F8C{jp22rGL;{A@J>QRt5<AHM*
o2Cg$MLX9AWA;;xS33dJk!=1k&?k-
WDzrmmaij;z9SjFkyA<@TC0MEy8Jw)Vj8Vn{7^E|{T^e^lD4KTe79QH1xKy?03HF`i1e_sXy<{1qjdXjCAc>ehiZvJ_@RtPx%%-
|U=YyNq=zJT-
3hve%JEdK4j3poEArT$5+{UKRt43k2QKJu=M@BfN63o%UmaoD|m75)!n$n(eIk@`O|c!tY5e+=pW#I<)Ai^%`UKmUr#|3Ow5%KvFKE)bB@MGQ-
)^~@DUml1;KU0w*Ji-
#USfi5HdE;t=1V3NAvnRVAccfshvpF+x>K~?Iqd=3=IKdy{I|1OL=et|CPdv$8xP){}oWa}J&(+4Dd08TgG0rUam9YlAuLIZHR16RlV1fn}$3I
Kt8bvY2a|NPa;$B)(@RX+X{1|n(uJ>G>BXfXF@HbQpP^FL9aznX~j{MD%Ee~{;|=AXYub^dCU`X^cb`Fn$$ze+xqef|f5O|mg;g3~v#EAZv;o4
oipLFt=}cM$!GR%jE99)o9C#TkQ&DEbwBffO?5X8`moz6%t8EK>b973Bt;0&S=uu(I~QJGlMt<~x9nK7Y*JUmw-}cd%J6+%8}F^T+(-
uV}u15T$=v=Z^ukC(xu6fk3GKt~*<^24dCUzr61L4}%J<jsFw;sWScvTa5sH|1zQaP{#hRID9*D(f%(xJ;fMw!?U}TISvyj-
v0&E9w?&dabuk|sO%B(``1TBv;PaFKdOBEDWqz&!_ZI!d!G!2qvue-bcbER?SFUYXn=I|{`V_dA>jV^7(B!7xq(0tMR(_K!TaB1-
sFyz?w@}K#UG1Q|FZVK1GOjAs1ZfgY*sdkES#Q|^emiiz60o4meB7&x}z1!!s!lN9rF{2?szEx1jN&8M?SrFAawuyGbsN2`kyHDS2<8u7FwVVu
F0Vg#rmHXKmMh~iu2+E1_CF~pFb~N5XkrylvpN{Ie*QYS8JR<pElv+E0N4d=KR%fo>kxi>GuS5=<@I5&?1@4^3^BL&b!yuON#l>Hy$$hd1Nxbv
n*mhsb6Q8WaR1X+qVbtM>+kL`KRXvPRiG9-7@~|LcphwP-yi0=+3(@KFtNP*{l@ed?Aqj#y7t4&_n;NAbw6i|IU+5^Fm<W<)7((Z;Y#S{JkQ51
bsB|&9|SPf9C8noX)jZ{P)u7F-{-
z>$6ADe|7i8nfa&Z{^nMm!ra`P=JWCqNS{Bc_@b)b5Okj1y}NIjAD!F5^*=v%o~!l0x{J$SR@LbFH^z62zw`CvlTG8z=Xv~!pIs`hU#ZT0dw#X
!SO2zi`qwiTXJi>k@JbfZxixC!cl3ulGJpQV|MS+u&EI_cD{nu2*2gbyZ=>hGwc}gA`qs|7e?5Ki-
!9C|zriys=>dG1+UWR>OxO7D3@3LtJ$cK?zu~2GG9SI$z|8nZx&9)BX+!^$SNr>hslUj<5C8m!zsIZWn{IZwHoopuP`^5byEWa^{bZhh^5+Ww-
Mw!7(v1o~_u-#3zh!Z8u~q!!79U*9wdVLs{$a83?Yy=Stu7waR|yDiU3x%|DuC%<buVb-OuryWI0{U@;CwBGqXPsu=aEMq@j^)SM~@!$LYshyl
pU3s72zX~M8G#-
=QAfR%KlFUJ8tKT1lUnoT}J`YYlV&qFc4p81g~9x6JjU<8VRizu2TThTigp8Inysd63$l@n0z^4zJi0J+XV!F>(;GaXyc1G+uGW^&}O1Vr0g1*
SrKmC8Uf#cozK4dxG4J#g8jIiFA`vFvbx#;(QAd;1Q>|VwmR_I)yBl7Lrsc<h@DV*X#WmOPr4U0@{9TfNFwI*e_~+1LJUNYDL@1`DYjw52F@0t
oiCys9313)5!&ynB5Jmq#dNq~Lj-&ScK*d!BE}=WR<ILxzDR)a>~fJoK=fLnK>-
HhGcyAhL61E0fIcKau?dyNUIj4yTK9rR&h!hA#1qX5N%?vL%vX2<L{BI{1UNr&`|Y=Lwg~Nf5j*$uIA4VPlZ7v$X4kQV4sX9b0=@w|pCwX>WFo
Oauv2!vNFd3x%SEmOM6VT+?sgKyXSYA$Y5xSMc|PF^Jn;muK|g_roltpfPyo}faxZA)E&2sXVh!eh;tIg|pE%c>vqcD+|B1J>v~a!%A^uN1&RS
SphX8*D&o^M_3)OkVdx3nB0BeyVEfBg=NKU&l5T9*ep7snl{p!-
eK+*}7MXv&o{qGxZaxVz|CK0oK0g`YMDG4TD8^C;p4LG`8K=Au|dk5Um#uw4w9FO1XhAC_545a?#zkcCRN`-
yB5%3Mz`D`Hm310S@3}?qbVde8$9bh-#DyoZzb~=-#c(ds5|2qZYv)<iam2J2JX>hyUI^F=D|4D$_4k03Fe-
%nkCfp0g<}vFRKp>ek{T~O+2Rc9nbgO{mbH%;T#uss3zI@pW?WMyxmt}56n23UJz{+O{XRC-^ify&>Wz9O5Wp!P)M=$xRY-Ao1kj9zBJpfC1bq
qaLLko~0SSR4-pW|1xx)*42kH;L>FUb6JOwHsl^#b!XV01m<2oMk?kps>ap`G81<O?cml@rP$Y>k3%z{+Q>F-
OGSEobPhe9?AzB4YlThju#i%BB^fjub#nD7Vu5bB&?A<rP2)!<m82&*;IsdV%@CF~6c~hYuhi_<83iVdsn3lS$$9i4YJ!k6L&gI&`Ao8?f@@PN
G%B-Xhqo3CM&O6P|EF&Ow9LQ>n5^W)l#;F9*HA1_#V+UIOL+6Do|$3eef2?#u24x*hSDd-V$-
(AwH9!PE=P*Fe&(0+P=a_d*+A#JO$THZQc74(Du>xfS8%DEJ1fe0I4zDPoTacG6zOqEfrJ$?DqH4QLUn6nWXmJY0q}&Q@^kDgm#Kp&q>!AVW|S
<1fZ<i~53&znFf3#$QQ^n0kTv8Zf&1jNdLG_|05#&K9AapG5KnmG}B)9kxcnH(=%Wwl>RwsUyd!&5-
dIXEh6vR(tf4ugXT|0XF{fv<JB;t=^CvKK=rY-
3bw)NdY?llWKA=XzX$Q0tsxAVCn_tYryDw_y`i<Y(322p`9;c9~c<md=Wwva*X(43l6Y+%mRftb8gj>$&Pa?aK-
U}99<7M&;`n(YzE*%e%gRR^FMiPj5+QFjeMhifrk5fGElw1eBd0SqU-
0m00F^Iai4~>MQG=X*i{PZHyd9>%?9Oa0}&>p;2W^=W64xA)9W8n%_;l2@7%>p#Uwpuk6!ZKl21YS;^CC1J*a&q9ajK8{{xSmP<bHd|2^{)gU0
T@Kmxe=XU0(T&x)=y3=;6zN&*nQ96HK@9)K@PCCTz(1bmEv-V}?q_Ns?jG62Ni8%xH7ND@-PN((Xa{SvG}=#~R-p|LU^Xwmbp^#pGHA?JG+q-
t^N4`VU?s6)NLeBc_U0=iW|^10$(XyfbWYF=nB9nOi%=UF1`je>8$%4fZaW^cJxa{{pbu$Lv`k{*XVpi-qMEPp%ffmUyCzRErUYMovk!{>kK`P
X^^H~&0%xz)Wu?l6yeP`>~I(se+Lzg#}>mZ#|2Spo<MzFfT&m!X|6Vt@3}M>$`FcD{(3Ju1CD5w=FbH(=!tw8o_qmsCzDX#G$8QR%KeYL8y>Ro
Tcqfaaf*p7ytaT65ABfUiHK4H$I`WVOcQSqY|IV7>;7u8kEyK=5OF5XnP3Ka1ouWn?u!#-
iXO>~owOea91lj<6Z{cELQ|SrR(ri6hq&=Ev6zB|v?3oiL~Xc9#a-
3)I>~%=$G5X`Fgoq+ZdCzqGLej=!=40|T5bLeTgtD;C#fvucT*jW42RNoj3GI1mNjfR)b%vfa&`*elrGS^M`M4-
7PClUX5>v_~)bs%&H)Am5Wb5c9MLIWz+?R{%c#0^Pd^5#cojsJFU<xfcXIocBrn0!SS0d0k>wz3kEVpziNIJ$pDyFF4@8?EysJ^!jVBakKK;Yp
*w16A;lSjvqhH`69IQUw^$RamV-
X;CvA_*)rTC3}T*do#K%EnVFe{4y}A{LAMAax+0A8mIPq_`L*uE_Y<)T2_AO72I%WTq3?6NFaw&QiN$V|x(n?;1+peRH|m?wjldSI1;`Mr6E-
S9>G0KlvN;HzekFnYya=FqZZrXC{yu&T6umZXfCL1|c>ZPQ=VMnX*h|M}Z<7%It+(D9(;<kz5gxyoAd`jKstzoJG#;*s%qu`0cgF74Tc!4(CYq
%EU-dnqgL&G`n}hi^Q6N6*d3rL5QohgzCPC4|7f1=du|CkwXTAl35I%0dKXSdI;-
hx>soi~gpC6<SyuE<%^@^?>td6nk6_XCFKO_(c1OkCTAP@)yLjB`q1t5F7aRKlfoWSwhUN-
O>yTENFKLpb`1+$yzHkNwnrFs6#{QP{%o&b+NHG1crTtI~OBtCj6mHO=HXZde3eCZ_{pUpFaKhFSsHaa@WR0!d>t9OoeJ73a9r2r4#f$-
;*E~9J|7X3$>KgxE4`4YQ#qk6$^G6Vzyfj}S-2m}IwKp+qZ1OkCTAP@)y0)apv5C{YUfj}S-2m}IwKp+qZggU_XJg}mb-_C{J{>5K<S5^ula2r
d_%PmXdCk0U`HOiR&0qhqO+qur1`7Bf6e17v%<@ml2c7D6q|MijJwYLNKJWjd0jEw@fbIr@LkpXNwm$xr#_eZc+w%dIJ@|6H>{~{0w1OkCTAP@
)y0)apv5C{YUfj}S-2m}IwKp+qZ1OkCTSXV3|xQK5v6>P`55Rpp&zGAz@MEG}dr%UkDmgx1jzq<m*(&;dMlls1R5$XiO<8R_&Q`48f_O-
8x6l^)>Q49W;znuBne-w!T`AuIw!_ENt1|a-
|ATkjo0DP%XlNPamhjCgeB!6uJ@YB3%5}x)6`&T53s&NGpi5RdGXgV2<bwaZOlzqXw5Rpr4vD0rdv1Lm+{IrEWpx_D|3lre%Y&JV^`0!~SDt_9
+=lMK*_^!i;WeQs?`eX+N_Qm%dzU!{LIG-nF%dqAjzH5288ORqnEYyMV9YJgtfdk-
+1a6c`+$f^Y+U$u`=thA7J3lRcwhXw~VvC;1JBcf>WlI*=qBWfiK_&ekgadSq0+ik2U5Lmf4q0zr?ss!396D4<zDsX!ze@llz}d;<sk?@To<4P
|9mene`Ok-jemOKGQ?T)q?d`4qZ}ZSEfB8$!=ScziL%&>E`8kj;vO6TyX$SF{5ID)phyP~hiv+qw8X`<4lMKLb?-
po>@!6qv7l$D9yuhJDNnjt)bkvxEux@DgE-bnMtw-X{JMR>4-
Q6JmoeB`Xpbri06z~Mn;ryqcekynA(tpT3HFT%shx$J}_LUDlxOC~+OP6E{Hh%k|p{?g~m!5t0*-
N>dLr=Hc^pSjr$N#&(`+>_3tt**buD^(Ws2#xnJt6RyynKfK?2wJ0mI)+>1l}4F9p6Gv3qH3aZ@u*ve~0i{_aPVE?Y0&tOU@PGCJxvv4*}a6At
DC|hyUzdP<&T_zh7_no<IHRPv3CE4coSD<Kd^Tzup?PW^a=cpR)2r>>ash1#(=#n!u-
T*m)wiZ(?F%etsVp_>`UB@xdK;OiW}aCZ2tkt7PL}+}RPo_j?n3B*FzcPCNzT{|_Gj9e3OT<L~6zoe+37*YT8{pS?v0+#<^7mYq*syxvw}Jb`y
R1b)=9^QosUT8C2?v)P^RzWbve{fJw*ix)528^razY~=kSd%cCOAp``jzy2byd20F+`9JG}m;#jD|6P6AXB)Nc$qDfHPCH*(lHBvpKcD08ot-v
imNol%Dbe1!Y~c&~gn|&TCBUQam_K`#|K>PnC!V(^!1)t*eC9Lqcag$28~;Sd#P>e0KX4=W7>NHp{#zpP85qBVXH`c(@tBRzPIL^2@_AJh&|l^
rJ7KE;k$@`D2PblmJ$AxY{yc$>jx)IjAAB&^(Q)F$343$v>~PTup)(eD>75Ry6M&z;G%V6!=CS}=N(0F`g{5VH0-
VjfYkAq`K4)a)@*{t5U(SRJWR_c7xjA`JfZK<5ivZWARkNkU>Gp7qc=WmFUz}7A%i6erMI+9Ceq!O;YdQN`9?AqVA@v~mlLulk{Wy*%!1?Kt&(
|`%bS5UJKi8`HlM82a%b84=K6kr(e!md>aQ#O(e`3;mJUDswtS!HH=SC;FfP79kHhDI@eA2x9c>+f#1$cP&?A>AI&)Wk}per|VRA6#qB6s)Qq3
WcCM(tf)%E0B?Ep*)?xPZjQ_Q#f&LG53ftDYXVjOt&F<1J+rpyXu*@w=5hBIw%wuw_dk>9k_I=7-
y#OeWml&iLx|ba)CIIb9kO`H8=u4j16s47+S8ar*Rdh(<iBWs@!imNO%n(tIBMq@O=rS|P>v{pm#;e__)1rv<@hNPg+~M>yXUSg`Oj%L|iZett
*=h}PgsU}0e)to+$VnE*Fc^3&ub=Z7~4q0#9{7pEnC#Mb!RHJzR2)-ar|Qds83D%T~<3Z#?e``0qGOJ2xiE`a-Q^wvbGBLkT2aqW-
j{t!#GoEsLHmK7duP<ZFd3=iv1(@PdJm*x?2cHRLR9u5=8Y-
H*2VW0gO9?yiee@^#x;L}Q=WL|kj{r&y)@Nlk_0RQ`V0bOb|63iFT2l8{leISf~s)RcJ(vcV*A7_CI@v7qSF9gOP#6QLLnJd9RRkC~n_$AAeiS
qXgEQFN5PQY&uL+V#H=JDavo`E|p=_8>Anzv7Fu%>%Xb8W)ty1NVy^AsjG^Y%Y%z0Di_YiW8J;uY|I?%5yy2C-
IoFdQ8q;F%sb060G5E|?|5BeD;S4{L}qPnZC|@n_})-EI1er;!P1K0M&;Tpq*2r3K{Q$BXPwNdcA7;a>A^y-W*~Xq-Iu0zQ)(ojMg3y<X_CMJF
&f9%N7ypA)w5|LLDCA_1XLfXj4B@p-
hrVC)xO3cZqFQXdiT=70Ey&2EjbhdF;bD8pPwA77@T_~{`2sZ%`uIjOf%<B}hu&oCR=v4em5<3HxXjvbs|ssg;)9bxahBmTg{5vI$(M1`pYI92
kcZYugyrK}GZczA>RmkkdK`dnCp6Rr8Q7T6%}Mv^`fV&9~MvT(!0q3vG@c>PP#bKxCQ8J_V2<Kk!h0Kg5pPzadu;e8PxAPr7VsUw4&G(wi_<}n
?bVP4M4RJmP#DII1|1bsR^C;N<x>FM#1=9A$b)wJ)AOCo`g{+^yL`ulird)8SE&~tn|=nn67_dtPDg$k99o-tkoxx%|-
rgZcofw@A3c!FX4U4;s%sw&AZDj}{Px09@-
K!85GQ2L1SnJ!tL#T6h5s5HO0zQXJGRB;2+_uXRpTuFQA6WF{tPai3L19K%fyGJ$7@o@X*_OGQSX*<Jj*cUQ6X?V2#;Xk>sVUIE;2lB{;S`_{t
KV1s2QUX#P&-A!Ku9Op$_k4VPw^W9O?=x3iVWk8ziq1;ehfGm-FV$hjRe#TbT2BcJl(F>pLXA{+59wb89V|5Z0E1%V7r0D3vD~gO{;pj)vxLH|
VNj3fiRGj-Q({<LWFdt4*)?98FUqGVztd?3HHcx=8&tukPKDR6P$#pB_EThi{PX~qsic68eZ*$pEd5LRJ{e_r46-
mo7fKAn3XP9pf=ban7XR%19w;DPp94N^T#XI{IYF-L6Ieb$w<F#{`JKGr*^GGd!s93sP=zUOsK?SicZQ_{i&Q%EJfgxUIcmj(?C&N&-
@nqp{*~cMhB%J=zXspd-5J~E>+lw9qJ5xz0(@9%<MaQIc(ePmx9<w&?=nj$+?grv@uhARrTC{9M4t>pluw~Pxp0Ak3KqAE(E8oQb``V-
lzk2`SDQD7xlBdIWV8G+Ov*@6hvEIp5Xi3;3hH0d*^s_QfbM+QQ|xkF@XU$t&z?cK0HT)?@LZpu!VGYNMoL+qU<)KlXAWLpnef|Jkp&X%dED0D
$G!HP0k`K2wE6owK*rwP%?@wxE%_q4V7<2+F4MTn2dE<y;*I)(F_8nwu&2))hA;HlWm&Gl)yc=N$|nsgpYrO<#@}V|k?lv{FMI-
~`EeVxX>SVzO!E`qG8H!=|58O&I3vDCOmg5AsJlB13vzve=*3QuqO(A{5MX|RVAm(W3G%ty;QNazo!}PgIxL1jnDt4!tx#K_e0wgTjkm;Tm#@D
tK>uQje*t73bPmMmHj{yLch%t)9}>N4(ir}n#|P@eT_({g!fzG+440?BO`kL}zv;5dC(qA83dpTrZ2JM<FO2qS7tk)#1;ZJzYCq!dkOxBO!sW<
&9Ho4jBA>=j4~yRv;Df6Yu8-
ddx{%NA9Q=NL!GE_X93iFs_eZz=j29Xl?{nI$Fx6ko=96A3n1D|E`wQoX)>Yb<1v{S=@pI##?k+pLPzV~mybqxHjPrLv`Ex4%Ib{4=pJPz{cNG
=&s`8so`}jFTedT2R0_&^H_7G$o3f!M!d+rzL@w-
1}`{(?CM+E^pHKfZV?dJvgh{;~|%G^qOVlgM4L4jExp9K;v=m6;ceqdb8U0(>DYAmi^bbXB@_`dcG>%Tcv|IJ-
E0HzBoeIROn4#_`&;m=7vg990V8TwaS`J>xUIrkS-`_Ie)`E#Z1VM!lI+6RC+(FO%-eM}1^23N4gHZBDUvzrbt&!S;wI^;1%ar-
=$W~HUa1Nuv$|Kroo-oO0XmD3*?27D-
t;~!`+KA?Qk$oLERXnVVQevtd4`9b!1DZu?P>}T<#f)X25$7Kf|2j@WbcW|3l1_jXt<jfJ&`gjAqxsd7vlz-@H4?)VO!#-
LwTacW+Y|@1tfFV0f)gq0gr_-
z^kj9n2zeOCVc>G0^tpWB2XP=i!3k2J@rOMgQ9OjN8xTqV<f#~md77wG^dL65gPDd!SJuP9Yc>T@rQcvaXcai(6gf(r>gc@_}maygro4_%uk}7
X75g!a-?Eiw$Pa~u6E%~7${GttDmX24v0W7p5^%iabv+y4-+yG|jcn=qD0JGrX!VO?{zJCLl9R(Y}0DN-
;m>s?iU=Tj@Hh{q_=8|G=Ak#tjQyQ=l2(^v+I!BTQY;}HrNk`fmti!c5ow`b>!j6%SdLo1DDuEmz8n6-
8v#Fw=t{t;7e2w84H5W2K<j)WYgvJ<Wks+v|J0+HGsobLdiO9$G)ON@Lq5&IWt%hrK?;_B6ia@?^o!!*29?*2n*`G8rqEh^0WSFYAj?=3eu3`N
ps#?ODH}YfTND&B?^(>dL_loJ7bAYH{*Lx#QuXZmhdUl&YsQN(x`AY=4chsK)M3aYgZn)D?w}{m>pe6Eu8oGVbjh{fMBL@g4Fiqy4#%m3X&D8!
I+hP*Pu##bITnETL{-psGwJ)=BYwe`fQ1@puwEzOS735YB>Z2hqRs4B_{J(MjDrCf5v*)k6eBk-
3Ui858R}~QFuNLs_=dZfwyBZj=*)hcVtFGMxpTC;+bf~KHR~2*fW;%bBKp+t6#zV3>KxzN+OlXIRo)}cacrBf-NIYx2+9p~cCv(t~Kh*Lo(S+)
33X!lX^Fu{Os4e?NAj4Fh?hnqN*^G6VXsL8W4v=-
kwnR5gLY<kP9x^`!f(6(w{;brkfqY`}mLqE}$5uJzOpTKoVAT!RknYbCxj)o8spKl{{}2dk@BXH-
&j#1{`ya_+B1DWHa(@T}^6SVUt~mZb;nep}
"""
COLORS, FRAMES = unpack(VIDEO)
