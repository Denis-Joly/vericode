// Two panels at the article's full text width. All coordinates are in points
// vertically and fractions of the available panel width horizontally.
#let workflow() = {
  let ink = rgb("#202020")
  let light = rgb("#f1f1f1")
  let stroke = 0.6pt + ink
  set text(font: "Helvetica Neue", size: 8.4pt, fill: ink, hyphenate: false)
  set par(leading: 1.3pt, justify: false)

  let panel(draw) = layout(size => {
    let w = size.width
    let node(x, y, width, height, body, shaded: false) = place(
      top + left, dx: x * w, dy: y,
      block(width: width * w, height: height, stroke: stroke, radius: 2pt,
        fill: if shaded { light }, inset: 1.5pt, align(center + horizon, body)),
    )
    let segment(x1, y1, x2, y2) = place(top + left,
      line(start: (x1 * w, y1), end: (x2 * w, y2), stroke: stroke))
    let arrowhead(x, y, upward: false) = place(top + left, dx: x * w, dy: y,
      if upward {
        polygon((0pt, 0pt), (-2pt, 4pt), (2pt, 4pt), fill: ink)
      } else {
        polygon((0pt, 0pt), (-4pt, -2pt), (-4pt, 2pt), fill: ink)
      })
    block(width: 100%, height: 77pt, draw(node, segment, arrowhead))
  })

  let prompts = panel((node, segment, arrowhead) => {
    segment(.36, 35pt, .45, 35pt)
    segment(.41, 12pt, .41, 58pt)
    for y in (12pt, 35pt, 58pt) {
      segment(.41, y, .46, y)
      arrowhead(.46, y)
    }
    node(0, 13pt, .36, 44pt, [Parent excerpt \ + failing-test \ summary], shaded: true)
    node(.46, 2pt, .54, 20pt, [No added finding])
    node(.46, 25pt, .54, 20pt, [Raw finding])
    node(.46, 48pt, .54, 20pt, [Raw finding + explanation])
  })

  let scoring = panel((node, segment, arrowhead) => {
    segment(.46, 15pt, .60, 15pt)
    arrowhead(.60, 15pt)
    segment(.46, 55pt, .60, 55pt)
    arrowhead(.60, 55pt)
    segment(.80, 42pt, .80, 28pt)
    arrowhead(.80, 28pt, upward: true)
    node(0, 2pt, .46, 26pt, [Check reply format])
    node(0, 42pt, .46, 26pt, [Run extracted code \ on target and group])
    node(.60, 2pt, .40, 26pt, [*Strict pass* \ format and group], shaded: true)
    node(.60, 42pt, .40, 26pt, [*Full-group pass* \ every check passes], shaded: true)
  })

  block(width: 100%, breakable: false, [
    #grid(columns: (1fr, auto, 1fr), column-gutter: 7pt,
      align(center, [#prompts #text(font: "Libertinus Serif", size: 9.3pt)[*(a)* One repair call per condition]]),
      line(angle: 90deg, length: 72pt, stroke: 0.45pt + rgb("#a0a0a0")),
      align(center, [#scoring #text(font: "Libertinus Serif", size: 9.3pt)[*(b)* Scoring each replacement block]]))
    #v(4pt)
    #align(center, text(size: 8.4pt)[Separate format scoring was prespecified for 3 cases (9 replies) and applied retrospectively to 4 cases (12 archived replies).])
  ])
}
