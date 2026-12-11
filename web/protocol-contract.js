(function (root) {
  'use strict';
  const MAX_CIPHERTEXT_BYTES = 65536;
  const ID = /^[A-Za-z0-9_-]{8,128}$/;
  function object(value, name) {
    if (!value || typeof value !== 'object' || Array.isArray(value)) throw new TypeError(name + ' must be an object');
  }
  function validTimestamp(value) {
    if (typeof value !== 'string') return false;
    const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,3}))?Z$/.exec(value);
    if (!match) return false;
    const parts = match.slice(1, 7).map(Number);
    const millis = Number((match[7] || '').padEnd(3, '0') || 0);
    const date = new Date(0);
    date.setUTCFullYear(parts[0], parts[1] - 1, parts[2]);
    date.setUTCHours(parts[3], parts[4], parts[5], millis);
    return date.getUTCFullYear() === parts[0] && date.getUTCMonth() === parts[1] - 1 &&
      date.getUTCDate() === parts[2] && date.getUTCHours() === parts[3] &&
      date.getUTCMinutes() === parts[4] && date.getUTCSeconds() === parts[5] && date.getUTCMilliseconds() === millis;
  }
  function validateDevice(device) {
    object(device, 'device');
    if (!ID.test(device.id || '') || !ID.test(device.accountId || '')) throw new TypeError('Device and account IDs must be opaque identifiers');
    if (!validTimestamp(device.createdAt)) throw new TypeError('Device createdAt must be UTC RFC 3339');
    if (device.revokedAt !== null && !validTimestamp(device.revokedAt)) throw new TypeError('revokedAt must be null or UTC RFC 3339');
    if (device.revokedAt !== null && Date.parse(device.revokedAt) < Date.parse(device.createdAt)) throw new TypeError('revokedAt cannot precede device creation');
    if (typeof device.label !== 'string' || !device.label.trim() || device.label.length > 80) throw new TypeError('Device label is invalid');
    return Object.freeze({ ...device });
  }
  function canonicalBase64Url(value) {
    if (typeof value !== 'string' || !/^[A-Za-z0-9_-]+$/.test(value) || value.length % 4 === 1) return false;
    const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
    const remainder = value.length % 4;
    if (remainder === 2 && (alphabet.indexOf(value[value.length - 1]) & 15) !== 0) return false;
    if (remainder === 3 && (alphabet.indexOf(value[value.length - 1]) & 3) !== 0) return false;
    return true;
  }
  function validateEnvelope(envelope, context) {
    object(envelope, 'envelope'); object(context, 'context');
    if (!ID.test(envelope.id || '') || !ID.test(envelope.conversationId || '') || !ID.test(envelope.senderDeviceId || '')) throw new TypeError('Envelope identifiers are invalid');
    if (!ID.test(context.conversationId || '') || envelope.conversationId !== context.conversationId) throw new TypeError('Envelope conversation does not match authorized conversation context');
    if (envelope.senderDeviceId !== context.authenticatedDeviceId) throw new TypeError('Sender device does not match authenticated session');
    if (!Array.isArray(context.memberDeviceIds) || context.memberDeviceIds.some(id => !ID.test(id || '')) || new Set(context.memberDeviceIds).size !== context.memberDeviceIds.length || !context.memberDeviceIds.includes(envelope.senderDeviceId)) throw new TypeError('Sender device is not an active conversation member');
    if (typeof envelope.protocol !== 'string' || !/^[a-z0-9][a-z0-9._-]{0,63}$/.test(envelope.protocol)) throw new TypeError('Protocol identifier is invalid');
    if (!Number.isSafeInteger(envelope.protocolVersion) || envelope.protocolVersion < 1) throw new TypeError('Protocol version is invalid');
    if (!canonicalBase64Url(envelope.ciphertext)) throw new TypeError('Ciphertext must be canonical unpadded base64url');
    const ciphertextBytes = Math.floor(envelope.ciphertext.length * 3 / 4);
    if (ciphertextBytes < 1 || ciphertextBytes > MAX_CIPHERTEXT_BYTES) throw new TypeError('Ciphertext exceeds transport limit');
    if (!validTimestamp(envelope.createdAt)) throw new TypeError('createdAt must be UTC RFC 3339');
    if (envelope.expiresAt !== null && !validTimestamp(envelope.expiresAt)) throw new TypeError('expiresAt must be null or UTC RFC 3339');
    if (envelope.expiresAt !== null && Date.parse(envelope.expiresAt) <= Date.parse(envelope.createdAt)) throw new TypeError('expiresAt must be later than createdAt');
    return Object.freeze({ ...envelope });
  }
  function validateConversation(conversation, accountDeviceIds) {
    object(conversation, 'conversation');
    if (!ID.test(conversation.id || '') || !['direct', 'group'].includes(conversation.kind)) throw new TypeError('Conversation identity or kind is invalid');
    if (!validTimestamp(conversation.createdAt)) throw new TypeError('Conversation createdAt must be UTC RFC 3339');
    if (!Array.isArray(conversation.memberDeviceIds) || conversation.memberDeviceIds.length < 2 || conversation.memberDeviceIds.length > 256) throw new TypeError('Conversation membership count is invalid');
    if (new Set(conversation.memberDeviceIds).size !== conversation.memberDeviceIds.length || conversation.memberDeviceIds.some(id => !ID.test(id))) throw new TypeError('Conversation member device IDs are invalid or duplicated');
    if (Array.isArray(accountDeviceIds) && conversation.memberDeviceIds.some(id => !accountDeviceIds.includes(id)) && conversation.kind === 'direct') throw new TypeError('Direct conversation contains an unknown device');
    return Object.freeze({ ...conversation, memberDeviceIds: [...conversation.memberDeviceIds] });
  }
  root.RSLNProtocolContract = Object.freeze({ validateDevice, validateEnvelope, validateConversation, MAX_CIPHERTEXT_BYTES });
  if (typeof module !== 'undefined' && module.exports) module.exports = root.RSLNProtocolContract;
})(typeof window !== 'undefined' ? window : globalThis);
