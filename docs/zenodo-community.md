# Setting up the Atlas community on Zenodo

A Zenodo community gives depositors who have no suitable repository a place to upload their data under the Atlas name. Each upload gets its own DOI, which they then give in the Atlas deposit form. Zenodo accepts any file type, up to 50 GB and 100 files per record.

Program: a web browser. Time: about 10 minutes.

1. Sign in at zenodo.org with your personal account (the same one connected to your personal GitHub account).
2. Click the **plus icon** at the top and choose **New community**.
3. Enter the community **name**: `African Omics Atlas`, and an **identifier**: `african-omics-atlas`. Check: the community page opens.
4. Open the community's **Settings** tab:
   - **Edit community profile**: add a short description ("Data for studies listed in the African Omics Atlas, an open catalog of omics research involving Africa, founded by Oluwaseun O. Ajayi"), the Atlas website address, and a logo if you have one.
   - **Add about/curation policy pages**: in the curation policy, say that the community accepts datasets from studies that meet the Atlas scope, that each upload should carry the study's AOA identifier in its description once issued, and that uploads which do not fit will be declined.
   - **Set submission policy**: look through the options and keep review on, so that uploads from other people reach you as submissions to accept or decline.
5. Copy the community's web address. In `site/deposit.js`, find the sentence that begins "No suitable repository?" and add: "add it to the African Omics Atlas community (<address>)". Commit and push. Check: the deposit page shows the new sentence.
6. Decide routine: when a submission arrives, Zenodo notifies you; open **Review submissions** in the community, check that it belongs to an Atlas study, and accept or decline.
