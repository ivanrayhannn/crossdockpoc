/** Title of the screen (DS_Part_List C6 / DS_Mapping C7). Both tabs carry their own function buttons. */
export function PageHeader() {
  return (
    <div style={{ display: 'flex', alignItems: 'flex-start', gap: 24, padding: '20px 28px 0' }}>
      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 7, fontSize: 11.5, color: 'var(--color-neutral-600)', marginBottom: 5 }}>
          <span>Master</span>
          <span>/</span>
          <span style={{ color: 'var(--color-text)' }}>Cross Dock Part Master</span>
        </div>
        <h1 style={{ fontSize: 31, margin: '0 0 4px' }}>Cross Dock Part Master</h1>
      </div>
    </div>
  );
}
