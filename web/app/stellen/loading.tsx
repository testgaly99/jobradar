// Ladeanzeige für /stellen: erscheint sofort beim Aufruf, bis die Liste vom Server kommt.
export default function Laden() {
  return (
    <div className="seitenkopf">
      <h1>Stellen</h1>
      <p className="gedaempft" role="status">Stellen werden geladen …</p>
    </div>
  );
}
