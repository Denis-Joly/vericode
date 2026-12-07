#let ink = rgb("#182b34")
#let teal = rgb("#196858")
#let grey = rgb("#526572")
#let sans = "Helvetica Neue"
#let figs = "/results/figures/upstream/"
#let stylesheet(body, kind: "Research report") = {
  set document(author: "VeriCode", title: "Do raw Sonar warnings improve Python repairs?")
  set page(paper:"a4", margin:(x:17mm, top:21mm, bottom:19mm),
    header-ascent: 5mm, footer-descent: 6mm,
    header: [#set text(font:sans,size:8.5pt,fill:ink)
      *VeriCode* #h(1fr) #kind #v(-1mm) #line(length:100%,stroke:.65pt+ink)],
    footer: [#line(length:100%,stroke:.65pt+ink) #v(-.8mm)
      #set text(font:sans,size:8pt,fill:grey); Upstream repair study #h(1fr) 7 December 2026 #h(9pt)
      #context text(weight:"bold",fill:ink,counter(page).display("1"))])
  set text(font:"STIX Two Text",size:11.6pt,fill:ink)
  set par(leading:.62em,justify:false)
  set raw(theme:none)
  show link: it => text(fill:teal,it)
  body
}
#let kicker(t) = block(above:0pt,below:3pt,text(font:sans,weight:"bold",size:8pt,tracking:1pt,fill:teal,upper(t)))
#let title(t) = block(above:0pt,below:4mm,text(font:"STIX Two Text",size:26pt,weight:"semibold",t))
#let section(t) = block(above:3mm,below:1.2mm,text(font:sans,weight:"bold",size:12pt,t))
#let cap(n,t,body) = block(above:1mm,below:3mm,[#set text(size:10pt)
  *Fig. #n | #t* #body])
#let rule = line(length:100%,stroke:.55pt+rgb("#aebdbf"))
#let chart(name) = image(figs+name+".svg",width:100%)
#let nx = "https://github.com/networkx/networkx/commit/7c016c49a8e5f9f5bf46406633ed27f5c74ae768"
#let cp = "https://github.com/python/cpython/commit/1a815389cccef2e28e2d27f14e71a1b708cfb20f"
#let mi = "https://github.com/more-itertools/more-itertools/commit/ada89cfa1318bb3438afab05a38b867f2e8c0106"
#let py = "https://github.com/py-pdf/pypdf/commit/fcd1aed0f762d5c26eba9bcdff4eb8e0eb39ca8f"
