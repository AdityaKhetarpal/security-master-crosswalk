// The hand check of the name rule as one dot per security: blue = the right security anyway, amber = genuinely wrong,
// hollow = unclear. Colour carries meaning only, as everywhere on the site.
export default function Dots({ yes, no, unclear }: { yes: number; no: number; unclear: number }) {
  const dots = [
    ...Array.from({ length: yes }, () => "yes"),
    ...Array.from({ length: no }, () => "no"),
    ...Array.from({ length: unclear }, () => "unclear"),
  ];
  return (
    <figure className="dots-fig">
      <div className="dots" role="img" aria-label={`${yes} right, ${no} wrong, ${unclear} unclear, out of ${dots.length}`}>
        {dots.map((d, i) => <i key={i} className={d} />)}
      </div>
      <figcaption className="dots-key">
        <span><i className="yes" aria-hidden="true" /><b>{yes}</b> were the right security anyway</span>
        <span><i className="no" aria-hidden="true" /><b>{no}</b> were genuinely wrong</span>
        <span><i className="unclear" aria-hidden="true" /><b>{unclear}</b> were unclear</span>
      </figcaption>
    </figure>
  );
}
