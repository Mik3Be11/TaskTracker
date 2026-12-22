import React, {
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react';

import { api } from '../api/client';
import { useApp } from '../context/AppContext';

import './TeamPage.css';
import ConfirmationDialog from './ConfirmationDialog';


const ROLE_LABELS = {
  owner: 'Владелец',
  manager: 'Менеджер',
  member: 'Участник',
};


function getErrorText(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === 'string') {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail.map((item) => item?.msg ?? item).join(', ');
  }

  return 'Не удалось выполнить запрос';
}


function formatDate(value) {
  return new Date(value).toLocaleDateString('ru-RU');
}


function TeamPage() {
  const {
    user,
    workspaces,
    currentWorkspace,
    currentWorkspaceId,
    switchWorkspace,
    refreshWorkspaces,
  } = useApp();


  const role = currentWorkspace?.role;
  const isGroup = currentWorkspace?.kind === 'group';

  const isOwner = role === 'owner';
  const canManageTeam = isOwner || role === 'manager';


  const [members, setMembers] = useState([]);
  const [invitations, setInvitations] = useState([]);

  const [groupName, setGroupName] = useState('');
  const [invitationRole, setInvitationRole] = useState('member');

  const [createdInviteLink, setCreatedInviteLink] = useState('');

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  co���q�^