import { AppShell } from '../../components/shell/AppShell';
import type { RouteKey } from '../../routes';
import { BreadcrumbBar } from '../../components/shell/BreadcrumbBar';
import { DestMappingTab } from './components/DestMappingTab';
import { DestModal } from './components/DestModal';
import { HistoryModal } from './components/HistoryModal';
import { NoticeModal } from './components/NoticeModal';
import { PageHeader } from './components/PageHeader';
import { PartListTab } from './components/PartListTab';
import { PartModal } from './components/PartModal';
import { UploadModal } from './components/UploadModal';
import { ViewTabs } from './components/ViewTabs';
import { useCrossdockState } from './useCrossdockState';

const ACTIVE_ITEM = 'Cross Dock Part Master';

/** XD01 Cross Dock Part Master: the Part List and Mapping Destination tabs on one screen. */
export function CrossdockMasterSettingPage({ onNavigate }: { onNavigate: (route: RouteKey) => void }) {
  const state = useCrossdockState();
  const { view, setView, modal, notice, dismissNotice, confirmYes } = state;

  return (
    <AppShell activeItem={ACTIVE_ITEM} onNavigate={onNavigate} breadcrumb={<BreadcrumbBar simLabel="none" />}>
      <PageHeader />
      <ViewTabs view={view} onSelect={setView} />

      {view === 'part' && <PartListTab state={state} />}
      {view === 'dest' && <DestMappingTab state={state} />}

      {modal === 'part' && <PartModal state={state} />}
      {modal === 'dest' && <DestModal state={state} />}
      {modal === 'upload' && <UploadModal state={state} />}
      {modal === 'history' && <HistoryModal state={state} />}
      {notice && <NoticeModal notice={notice} onClose={dismissNotice} onYes={confirmYes} />}
    </AppShell>
  );
}
