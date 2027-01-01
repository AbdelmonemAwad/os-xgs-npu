<!-- reviewed: 2027-01-01 -->
# XGS: Certificate Import

A provider of certificates often sends a file that OPNsense cannot read: `.pfx`, `.p12`, `.p7b` or `.cer`. This page
opens such a file and puts its certificates where OPNsense keeps them, under **System: Trust**.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Certificate Import** in the menu |
| What it reads | `.pfx` and `.p12` with their password, `.p7b`, `.p7c`, `.der`, `.cer`, `.crt`, and PEM text |
| What it changes | Nothing while you read the file. **Import into System: Trust** adds what the list shows |
| When to open it | You have a certificate as a file, and **System: Trust** says it does not know it |
| Where it all happens | On your firewall. The file and its password go nowhere else, and neither is kept |

## Bring in a certificate

1. **File**: choose it on your computer.
2. **Password**: the one you got with a `.pfx` or `.p12`, or with a PEM file whose private key is encrypted. Leave it
   empty for the others.
3. **Description**, if you like: it is put in front of each name, so that you find them again later.
4. **Read the file**. The list below shows what is in it. Nothing has been stored yet.
5. **Import into System: Trust**. A message then says for each certificate *Added*, or *Not added* and why.

![The Certificate Import page: a file chosen, and the certificates read from it](../images/manual/xgs-certificate-import/page.webp)

| | | |
| --- | --- | --- |
| 1 | **Name**, **Issued by** | For whom the certificate is, and who signed it |
| 2 | **Valid until** | Look at it before you import: a certificate that has run out helps nobody |
| 3 | **Imported as** | *a certificate, with its private key* is what a web page or a VPN needs. *a certificate* alone cannot be used for that |
| 4 | *an authority* | The signer's own certificate. It goes under **Authorities**, and OPNsense hands it out along with yours |

## Put it to use

The certificate is now under **System: Trust: Certificates**. For the firewall's own web page choose it under
**System: Settings: Administration**, as **SSL Certificate**, and save. Your browser asks you to sign in again.

## When something is wrong

| It says | What to do |
| --- | --- |
| *The PKCS#12 file could not be opened*, or *The private key could not be read* | The password is wrong or missing. Type it again, then **Read the file** |
| *No certificate was found in the file* | The file is something else. A `.zip` has to be opened first |
| *The file could not be read* | It is larger than 1 MB, so no certificate, or the firewall did not answer. Try once more |
| *A certificate*, and no key | The key is in another file, or stayed on the computer that asked for the certificate. Ask for a `.pfx` |
| *Not added* | The reason stands beside it, in the words of **System: Trust** |
| The same certificate stands there twice | You imported it twice. Delete one of them under **System: Trust** |

## Questions

**Is the private key safe?** It goes from your browser to your firewall over the page's own encrypted connection,
and is stored as OPNsense stores every key.

**Does it renew by itself?** No. For certificates that renew themselves there is OPNsense's plugin *os-acme-client*.

## More

- [The pages, one by one](../guide/the-pages.md#xgs-certificate-import): how this page came to be as it is
