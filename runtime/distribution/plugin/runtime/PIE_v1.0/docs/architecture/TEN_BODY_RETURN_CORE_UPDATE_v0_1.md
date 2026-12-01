# TEN_BODY_RETURN_CORE_UPDATE_v0_1

## Direct read

\[
\mathcal T_{10}=B_8\oplus R\oplus C
\]

\[
B_8=\{1,2,3,4,5,6,9,10\}
\]

\[
\Phi_{\rm phys}(B_8)=3_{\rm spatial}+1_{\rm time}+4_{\rm force}
\]

\[
R=7=\operatorname{Fer},\qquad C=8=\operatorname{Close\_one}
\]

\[
10\xrightarrow{\operatorname{Transport\_nonerase}}11\xrightarrow{\operatorname{EpochClose}_{11}/\operatorname{Instantiate}_1}1
\]

So the update is:

\[
\boxed{
10=(3+1+4)+1_{\rm reconstruct}+1_{\rm close},
\qquad
11=\text{return after carry}
}
\]

## Intuitive read

The ring order stays source-seated.
The new read is a second chart, not a replacement.

- slots `1..6` are the structural build face
- slot `7` is reconstruct
- slot `8` is close
- slot `9` is render
- slot `10` is carry
- seat `11` is the hidden return entered after carry and exited by reseed

So the cycle reads:

\[
\text{world}
\to
\text{reconstruct}
\to
\text{close}
\to
\text{render}
\to
\text{carry}
\to
\text{return}
\to
\text{next world}
\]

## Canonical law guards

\[
\Phi_{\rm phys}\neq\Phi_{\rm ring}
\]

\[
11\notin\mathcal T_{10}
\]

\[
\{9,10\}\subset B_8
\]

\[
R=7,\qquad C=8
\]
